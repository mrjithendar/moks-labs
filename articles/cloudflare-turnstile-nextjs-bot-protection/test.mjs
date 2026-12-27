// Port of the article's TypeScript to plain JavaScript (types removed).
// Changes needed to run here: the Siteverify address is a made-up example.com one;
// isProductionEnv, effectiveEnv, settings, zod and the database are small stubs.
console.log("node", process.version);
let failures = 0;
function check(name, cond, detail = "") {
  if (cond) console.log("ok      " + name);
  else { failures++; console.log("NOT OK  " + name + (detail ? " -> " + detail : "")); }
}

const SITEVERIFY = "https://example.com/turnstile/v0/siteverify";
let production = false;
let runtimeEnv = {};
const isProductionEnv = () => production;
const effectiveEnv = async () => runtimeEnv;

const TEST_SITE_KEY = "1x00000000000000000000AA";
const TEST_SECRET = "1x0000000000000000000000000000000AA";

function turnstileSiteKey(env = process.env) {
  return env.TURNSTILE_SITE_KEY || (isProductionEnv() ? undefined : TEST_SITE_KEY);
}
function turnstileSecret(env = process.env) {
  return env.TURNSTILE_SECRET_KEY || (isProductionEnv() ? undefined : TEST_SECRET);
}
async function turnstileKeys() {
  const env = await effectiveEnv();
  return { siteKey: turnstileSiteKey(env), secret: turnstileSecret(env), production: Boolean(env.TURNSTILE_SITE_KEY) };
}

async function verifyTurnstile(token, ip) {
  const { secret } = await turnstileKeys();
  if (!secret || !token) return false;
  try {
    const body = new URLSearchParams({ secret, response: token, ...(ip ? { remoteip: ip } : {}) });
    const res = await fetch(SITEVERIFY, {
      method: "POST",
      body,
      signal: AbortSignal.timeout(10_000),
    });
    const data = await res.json();
    return data.success === true;
  } catch {
    return false;
  }
}

// ---- stubs for submitContact ----
class PostError extends Error { constructor(m, status, issues) { super(m); this.status = status; this.issues = issues; } }
let log = [];
let counts = { mine: 0, all: 0 };
let contactFormOn = true;
const getSettings = async () => ({ features: { contactForm: contactFormOn } });
const contactInput = { safeParse(raw) {
  const ok = raw && typeof raw.email === "string" && raw.email.includes("@") && typeof raw.message === "string" && raw.message.length > 0;
  return ok ? { success: true, data: raw } : { success: false, error: { issues: [{ message: "bad input" }] } };
} };
const verifyForContact = async (t, ip) => { log.push("turnstile"); return verifyTurnstile(t, ip); };

async function submitContact(raw, turnstileToken, ip, { signedIn = false } = {}) {
  if (!(await getSettings()).features.contactForm) throw new PostError("The contact form is closed.", 403);
  const parsed = contactInput.safeParse(raw);
  if (!parsed.success) throw new PostError("Please check the form.", 400, parsed.error.issues.map((i) => i.message));
  if (!signedIn && !(await verifyForContact(turnstileToken, ip))) throw new PostError("Please complete the human verification again.", 400);
  log.push("ratelimit");
  const { mine, all } = counts;
  if (mine >= 3 || all >= 100) throw new PostError("Too many messages right now. Please try again later.", 400);
  log.push("insert");
}

const realFetch = globalThis.fetch;
const realTimeout = AbortSignal.timeout;
let calls = [];
function stubFetch(fn) { calls = []; globalThis.fetch = async (url, opts) => { calls.push({ url, opts }); return fn(url, opts); }; }
const json = (o) => new Response(JSON.stringify(o));

try {
  // 1. key fallback
  production = false;
  check("outside production with no keys, the always-pass test keys apply",
    turnstileSiteKey({}) === TEST_SITE_KEY && turnstileSecret({}) === TEST_SECRET);
  check("configured keys win over the test keys",
    turnstileSiteKey({ TURNSTILE_SITE_KEY: "abc" }) === "abc" && turnstileSecret({ TURNSTILE_SECRET_KEY: "def" }) === "def");
  production = true;
  check("in production with no keys both functions return undefined",
    turnstileSiteKey({}) === undefined && turnstileSecret({}) === undefined);

  // 2. fails closed without calling Cloudflare
  production = false; runtimeEnv = {};
  stubFetch(() => json({ success: true }));
  check("missing token returns false", (await verifyTurnstile(null)) === false);
  check("missing token does not call Siteverify", calls.length === 0, "calls=" + calls.length);
  production = true; runtimeEnv = {};
  check("missing secret (production, no keys) returns false", (await verifyTurnstile("XXXX.DUMMY.TOKEN.XXXX")) === false);
  check("missing secret does not call Siteverify", calls.length === 0, "calls=" + calls.length);

  // 3. request shape
  production = false; runtimeEnv = {};
  let seenTimeout;
  AbortSignal.timeout = (ms) => { seenTimeout = ms; return realTimeout.call(AbortSignal, ms); };
  stubFetch(() => json({ success: true }));
  const r1 = await verifyTurnstile("XXXX.DUMMY.TOKEN.XXXX", "203.0.113.7");
  check("success:true from Siteverify passes", r1 === true);
  const c = calls[0];
  check("request is a POST", c && c.opts.method === "POST");
  check("body is form-encoded (URLSearchParams) with secret and response",
    c && c.opts.body instanceof URLSearchParams && c.opts.body.get("secret") === TEST_SECRET && c.opts.body.get("response") === "XXXX.DUMMY.TOKEN.XXXX");
  check("remoteip is sent when the IP is known", c && c.opts.body.get("remoteip") === "203.0.113.7");
  await verifyTurnstile("tok");
  check("remoteip is left out when the IP is unknown", calls[1] && !calls[1].opts.body.has("remoteip"));
  check("timeout is AbortSignal.timeout(10_000)", seenTimeout === 10000, "saw " + seenTimeout);
  check("the signal is passed to fetch", c && c.opts.signal instanceof AbortSignal);
  AbortSignal.timeout = realTimeout;

  // 4. strict success
  const strict = [
    ["success false", () => json({ success: false, "error-codes": ["timeout-or-duplicate"] })],
    ["success is the string \"true\"", () => json({ success: "true" })],
    ["success field missing", () => json({ hostname: "x" })],
    ["non-JSON error page", () => new Response("<html>502</html>")],
    ["fetch throws", () => { throw new TypeError("fetch failed"); }],
  ];
  for (const [name, fn] of strict) {
    stubFetch(fn);
    const r = await verifyTurnstile("tok");
    check("fails closed: " + name, r === false, "got " + r);
  }

  // 5. order of checks in submitContact
  globalThis.fetch = realFetch;
  const good = { name: "A", email: "a@example.com", subject: "s", message: "hello" };
  async function run(raw, token, opts, fetchAnswer) {
    log = []; counts = { mine: 0, all: 0 };
    stubFetch(() => json(fetchAnswer));
    try { await submitContact(raw, token, null, opts); return null; } catch (e) { return e; }
  }
  let e = await run({ email: "nope" }, "tok", {}, { success: true });
  check("invalid fields are refused (400) before Turnstile is asked", e && e.status === 400 && !log.includes("turnstile") && calls.length === 0, JSON.stringify(log));
  e = await run(good, "tok", {}, { success: false });
  check("a rejected token gives 400 and nothing is inserted", e && e.status === 400 && !log.includes("insert") && !log.includes("ratelimit"), JSON.stringify(log));
  e = await run(good, null, {}, { success: true });
  check("a missing token gives 400 and nothing is inserted", e && e.status === 400 && !log.includes("insert"), JSON.stringify(log));
  e = await run(good, "tok", {}, { success: true });
  check("a valid token goes Turnstile, then rate limit, then insert", e === null && log.join(",") === "turnstile,ratelimit,insert", JSON.stringify(log));
  e = await run(good, null, { signedIn: true }, { success: false });
  check("a signed-in visitor skips Turnstile", e === null && !log.includes("turnstile") && calls.length === 0 && log.includes("insert"), JSON.stringify(log));
  log = []; counts = { mine: 3, all: 0 }; stubFetch(() => json({ success: true }));
  e = null; try { await submitContact(good, "tok", null, {}); } catch (x) { e = x; }
  check("3 messages per hour per email blocks the 4th, after Turnstile", e && e.status === 400 && log.join(",") === "turnstile,ratelimit", JSON.stringify(log));
  log = []; counts = { mine: 0, all: 100 }; stubFetch(() => json({ success: true }));
  e = null; try { await submitContact(good, "tok", null, {}); } catch (x) { e = x; }
  check("100 messages per hour site-wide blocks further ones", e && e.status === 400 && !log.includes("insert"), JSON.stringify(log));
  contactFormOn = false;
  e = await run(good, "tok", {}, { success: true });
  check("a closed contact form gives 403 before anything else", e && e.status === 403 && log.length === 0, JSON.stringify(log));
} finally {
  globalThis.fetch = realFetch;
  AbortSignal.timeout = realTimeout;
}

console.log(failures ? failures + " check(s) NOT OK" : "all checks ok");
process.exit(failures ? 1 : 0);
