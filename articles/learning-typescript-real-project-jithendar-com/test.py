import os, subprocess, sys, tempfile

d = tempfile.mkdtemp(dir=os.environ.get("TMPDIR"))
fails = 0


def run(name, code, ext="ts"):
    p = os.path.join(d, name + "." + ext)
    with open(p, "w") as f:
        f.write(code)
    r = subprocess.run(["node", p], capture_output=True, text=True, timeout=30, cwd=d)
    if ext == "ts" and r.returncode != 0 and ("ERR_UNKNOWN_FILE_EXTENSION" in r.stderr or "nknown file extension" in r.stderr):
        r = subprocess.run(["node", "--experimental-strip-types", p], capture_output=True, text=True, timeout=30, cwd=d)
    return r


def check(desc, cond, seen=""):
    global fails
    if cond:
        print("ok", desc)
    else:
        print("NOT OK", desc, "- saw:", repr(seen))
        fails += 1


def lines(r):
    return r.stdout.strip().split("\n")


print("node", subprocess.run(["node", "--version"], capture_output=True, text=True).stdout.strip())
print("python", sys.version.split()[0])

probe = run("probe", "const x: number = 1;\nconsole.log(x);\n")
TS_OK = probe.returncode == 0 and probe.stdout.strip() == "1"
print("node can run .ts by stripping types:", TS_OK)

# 1. untyped JS typo (article code, plus a console.log to see the result)
r = run("a", """function readingTime(post, wordsPerMinute = 200) {
  const minutes = Math.max(1, Math.round(post.words / wordsPerMinute));
  return `${minutes} min read`;
}

console.log(readingTime({ title: "Hello", wordz: 1800 })); // typo: "wordz"
""", "js")
check("JS readingTime with typo 'wordz' returns 'NaN min read'", r.stdout.strip() == "NaN min read", r.stdout + r.stderr)

# 2. compiled output of the TS example
r = run("b", """"use strict";
function readingTime(post, wordsPerMinute = 200) {
    const minutes = Math.max(1, Math.round(post.words / wordsPerMinute));
    return `${minutes} min read`;
}
console.log(readingTime({ title: "Hello", words: 1800 }));
""", "js")
check("compiled readingTime({words:1800}) prints '9 min read'", r.stdout.strip() == "9 min read", r.stdout + r.stderr)

# 3. tagSlug JS-compatible part
r = run("c", r"""function tagSlug(tag) {
  return tag
    .toLowerCase()
    .normalize("NFKD")
    .replace(/[^\w\s-]/g, "")
    .trim()
    .replace(/[\s_]+/g, "-")
    .replace(/-+/g, "-");
}
console.log(tagSlug("Argo CD"));
try { tagSlug(42); } catch (e) { console.log(e.name + ": " + e.message); }
""", "js")
l = lines(r)
check("tagSlug('Argo CD') is 'argo-cd'", l[0] == "argo-cd", r.stdout + r.stderr)
check("tagSlug(42) throws 'TypeError: tag.toLowerCase is not a function' at runtime", len(l) > 1 and l[1] == "TypeError: tag.toLowerCase is not a function", r.stdout + r.stderr)

if TS_OK:
    # 4. readingTime(words, wpm) examples
    r = run("d", """function readingTime(words: number, wordsPerMinute: number = 200): string {
  const minutes = Math.max(1, Math.round(words / wordsPerMinute));
  return `${minutes} min read`;
}
console.log(readingTime(1800));
console.log(readingTime(1800, 300));
console.log((readingTime as any)("1800"));
""")
    l = lines(r)
    check("readingTime(1800) is '9 min read'", l[0] == "9 min read", r.stdout + r.stderr)
    check("readingTime(1800, 300) is '6 min read'", len(l) > 1 and l[1] == "6 min read", r.stdout + r.stderr)
    check("string '1800' still works at runtime through conversion", len(l) > 2 and l[2] == "9 min read", r.stdout + r.stderr)

    # 5. JSON.parse as Post
    r = run("e", """type Post = { slug: string; title: string };
const json = '{"slug": "hello", "headline": "Hello"}'; // the server renamed a field
const post = JSON.parse(json) as Post;                  // TypeScript is satisfied
console.log(post.title);                                // undefined at runtime
console.log(post.title.toUpperCase());                  // TypeError at runtime
""")
    check("first console.log prints undefined", r.stdout.strip() == "undefined", r.stdout)
    check("second throws TypeError: Cannot read properties of undefined (reading 'toUpperCase')", r.returncode != 0 and "TypeError: Cannot read properties of undefined (reading 'toUpperCase')" in r.stderr, r.stderr[-300:])

    # 6. readonly is compile-time only
    r = run("f", """interface Comment { readonly id: string; body: string }
const c: Comment = { id: "c1", body: "x" };
(c as any).id = "c2";
console.log(c.id, Object.isFrozen(c));
""")
    check("readonly does not freeze the object at runtime", r.stdout.strip() == "c2 false", r.stdout + r.stderr)

    # 7. any
    r = run("g", """const data: any = JSON.parse('{"title": "Hello"}');
console.log(data.title.toUpperCase());
try { data.tilte.toUpperCase(); } catch (e) { console.log("crash", (e as Error).name); }
""")
    l = lines(r)
    check("data.title.toUpperCase() works, data.tilte.toUpperCase() crashes at runtime", l == ["HELLO", "crash TypeError"], r.stdout + r.stderr)

    # 8. generics firstOr and optional chaining
    r = run("h", """function firstOr<T>(items: T[], fallback: T): T {
  return items[0] ?? fallback;
}
const n = firstOr([3, 5, 8], 0);
const s = firstOr(["a", "b"], "none");
console.log(n.toFixed(1), s.toUpperCase());
const tags = ["typescript", "react"];
console.log(tags[0]?.toUpperCase() ?? "no tags");
const none: string[] = [];
console.log(none[0]?.toUpperCase() ?? "no tags");
""")
    check("firstOr gives 3.0 and A; ?. with ?? gives TYPESCRIPT and 'no tags'", lines(r) == ["3.0 A", "TYPESCRIPT", "no tags"], r.stdout + r.stderr)

    # 9. safeJsonTitle (suggested answer)
    r = run("i", """function safeJsonTitle(text: string): string {
  let data: unknown;
  try {
    data = JSON.parse(text);
  } catch {
    return "Untitled";
  }
  if (typeof data === "object" && data !== null && "title" in data && typeof data.title === "string") {
    return data.title;
  }
  return "Untitled";
}
console.log(safeJsonTitle('{"title": "Hello"}'));
console.log(safeJsonTitle("not json"));
console.log(safeJsonTitle("null"));
console.log(safeJsonTitle('{"title": 5}'));
""")
    check("safeJsonTitle returns Hello / Untitled for bad JSON, null and non-string title", lines(r) == ["Hello", "Untitled", "Untitled", "Untitled"], r.stdout + r.stderr)

    # 10. lastOr, formatTags
    r = run("j", """function lastOr<T>(items: T[], fallback: T): T {
  return items.at(-1) ?? fallback;
}
const n = lastOr([1, 2, 3], 0);
const s = lastOr<string>([], "none");
console.log(n, s);
function formatTags(tags: string[], separator = ", "): string {
  return tags.join(separator);
}
console.log(formatTags(["a", "b"]));
console.log(formatTags(["a", "b"], " / "));
""")
    check("lastOr gives 3 and 'none'; formatTags gives 'a, b' and 'a / b'", lines(r) == ["3 none", "a, b", "a / b"], r.stdout + r.stderr)

    # 11. str helper, client key regex, modeLabel
    r = run("k", r"""const str = (v: unknown): string | null => (typeof v === "string" && v ? v : null);
console.log(str("a"), str(""), str(3), str(null));
const CLIENT_KEY = /^[A-Za-z0-9_-]{8,64}$/;
console.log(CLIENT_KEY.test("abcdefgh"), CLIENT_KEY.test("abcdefg"), CLIENT_KEY.test("a".repeat(64)), CLIENT_KEY.test("a".repeat(65)), CLIENT_KEY.test("abc def gh"));
type DiscussionMode = "open" | "locked" | "closed";
function canPost(mode: DiscussionMode): boolean {
  return mode === "open";
}
function modeLabel(mode: DiscussionMode): string {
  switch (mode) {
    case "open": return "Open";
    case "locked": return "Locked";
    case "closed": return "Closed";
    default: {
      const unhandled: never = mode;
      return unhandled;
    }
  }
}
console.log(canPost("open"), canPost("locked"), modeLabel("locked"));
""")
    l = lines(r)
    check("str keeps non-empty strings and maps everything else to null", l[0] == "a null null null", r.stdout + r.stderr)
    check("client key regex accepts 8-64 safe characters only", len(l) > 1 and l[1] == "true false true false false", r.stdout + r.stderr)
    check("canPost true only for open; modeLabel('locked') is Locked", len(l) > 2 and l[2] == "true false Locked", r.stdout + r.stderr)
else:
    print("SKIP: this node cannot run .ts files; type-stripping checks not run")

print("failures:", fails)
sys.exit(1 if fails else 0)
