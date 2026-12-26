"""What cert-manager does when a Certificate is due: the renewal time, the key, a forced renewal, the waits after failures.

cert-manager's controller and webhook run as local programs against a small Kubernetes (cluster.py). This test plays the
certificate authority for its own issuer, "lab-ca": it signs with openssl and chooses the dates, so a 90-day certificate can
have reached day 60 already. No clock is changed. For the waits of hours it moves the recorded time of the failure back.

"article": the article states it. "open": the article leaves it open, and this run answers it. "differs": this run
contradicts the article.
"""
import base64
import json
import re
import subprocess
import sys
import threading
import time
from datetime import datetime, timedelta, timezone

from cluster import Cluster, Refused, check, finish, free_port, show, until

DAY, HOUR, MINUTE = timedelta(days=1), timedelta(hours=1), timedelta(minutes=1)
API = "/apis/cert-manager.io/v1"
HERE = f"{API}/namespaces/default"
# The article's certificate, word for word.
ARTICLE = """apiVersion: cert-manager.io/v1
kind: Certificate
metadata:
  name: app-example-com
  namespace: default
spec:
  secretName: app-example-com-tls
  dnsNames:
    - app.example.com
  issuerRef:
    group: cert-manager.io
    kind: ClusterIssuer
    name: letsencrypt-dns
  duration: 2160h      # 90 days, the documented default
  renewBefore: 720h    # 30 days; the default is 1/3 of the issued lifetime
  privateKey:
    rotationPolicy: Always   # the default since v1.18.0
"""
# The kind of the lab's own issuer, as every issuer that isn't part of cert-manager brings one.
OWN_ISSUER = {"apiVersion": "apiextensions.k8s.io/v1", "kind": "CustomResourceDefinition", "metadata": {"name": "issuers.lab.example.com"}, "spec": {
    "group": "lab.example.com", "scope": "Namespaced", "names": {"kind": "Issuer", "listKind": "IssuerList", "plural": "issuers", "singular": "issuer"},
    "versions": [{"name": "v1", "served": True, "storage": True, "schema": {"openAPIV3Schema": {"type": "object"}}}]}}
# Stands in for Let's Encrypt under the name that the article's certificate uses: a certificate authority inside the cluster.
STAND_IN = """apiVersion: cert-manager.io/v1
kind: ClusterIssuer
metadata: {name: lab-root}
spec: {selfSigned: {}}
---
apiVersion: cert-manager.io/v1
kind: Certificate
metadata: {name: lab-root, namespace: cert-manager}
spec: {isCA: true, commonName: lab-root, secretName: lab-root, issuerRef: {name: lab-root, kind: ClusterIssuer}}
---
apiVersion: cert-manager.io/v1
kind: ClusterIssuer
metadata: {name: letsencrypt-dns}
spec: {ca: {secretName: lab-root}}
"""


def now():
    return datetime.now(timezone.utc)


def stamp(t):
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


def when(text):
    return datetime.fromisoformat(text)


def short(t):
    """A length of time in the largest units that fit: 22.5 days, 50 min, 12 s."""
    s = round(t.total_seconds())
    for size, unit in ((86400, "days"), (3600, "h"), (60, "min")):
        if abs(s) >= size:
            return f"{s / size:g} {unit}" if s * 100 % size == 0 else f"{s / size:.2f} {unit}"
    return f"{s} s"


class Authority(threading.Thread):
    """The lab's certificate authority. For each certificate name: how long its certificates live, how old they are when they
    are issued, and whether it signs, waits or refuses."""

    def __init__(self, k):
        super().__init__(daemon=True)
        self.k, self.rules, self.seen, self.serial = k, {}, {}, 1
        self.home = k.home / "authority"
        self.home.mkdir()
        k.command("openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-keyout", str(self.home / "ca.key"), "-out", str(self.home / "ca.crt"), "-subj", "/CN=lab-ca", "-days", "3650")

    def certificate(self, request, start, end):
        name = f"{self.serial:04d}"
        self.serial += 1
        folder = self.home / name
        folder.mkdir()
        (folder / "in.csr").write_bytes(request)
        (folder / "index").touch()
        (folder / "conf").write_text(f"[ca]\ndefault_ca=lab\n[lab]\ndatabase={folder}/index\nnew_certs_dir={folder}\nrand_serial=yes\ndefault_md=sha256\npolicy=any\ncopy_extensions=copy\n"
                                     f"certificate={self.home}/ca.crt\nprivate_key={self.home}/ca.key\n[any]\ncommonName=optional\n")
        dates = [t.strftime("%Y%m%d%H%M%SZ") for t in (start, end)]
        code, out = self.k.command("openssl", "ca", "-batch", "-notext", "-config", str(folder / "conf"), "-in", str(folder / "in.csr"), "-out", str(folder / "out.crt"), "-startdate", dates[0], "-enddate", dates[1])
        if code:
            raise RuntimeError(out)
        return (folder / "out.crt").read_bytes()

    def run(self):
        while True:
            try:
                for r in self.k("GET", f"{HERE}/certificaterequests")["items"]:
                    self.answer(r)
            except (Refused, OSError) as error:
                self.last = error  # it changed in between, or the test has ended
            time.sleep(0.1)

    def answer(self, r):
        name, uid = r["metadata"]["annotations"]["cert-manager.io/certificate-name"], r["metadata"]["uid"]
        if r["spec"]["issuerRef"].get("group") != "lab.example.com" or not any(c["type"] == "Approved" for c in r.get("status", {}).get("conditions", [])):
            return
        if uid not in self.seen:
            self.seen[uid] = (name, when(r["metadata"]["creationTimestamp"]), now())
        if any(c["type"] == "Ready" and c["reason"] in ("Issued", "Failed") for c in r["status"]["conditions"]):
            return
        life, age, act = self.rules[name]
        if act == "wait":
            return
        status = r["status"]
        ready = {"type": "Ready", "status": "True", "reason": "Issued", "message": "Signed by the lab", "lastTransitionTime": stamp(now())}
        if act == "sign":
            start = now().replace(microsecond=0) - age
            status["certificate"] = base64.b64encode(self.certificate(base64.b64decode(r["spec"]["request"]), start, start + life)).decode()
        else:
            ready |= {"status": "False", "reason": "Failed", "message": "The lab refuses to sign"}
            status["failureTime"] = stamp(now())
        status["conditions"].append(ready)
        self.k("PUT", f"{HERE}/certificaterequests/{r['metadata']['name']}/status", r)

    def requests(self, name):
        """When this test first saw each request for this certificate."""
        return [seen for n, _, seen in self.seen.values() if n == name]


class Lab:
    def __init__(self, k):
        self.k, self.ca = k, Authority(k)

    def spec(self, name, **more):
        return {"apiVersion": "cert-manager.io/v1", "kind": "Certificate", "metadata": {"name": name, "namespace": "default"},
                "spec": {"secretName": f"{name}-tls", "dnsNames": [f"{name}.example.com"], "issuerRef": {"group": "lab.example.com", "kind": "Issuer", "name": "lab-ca"}, **more}}

    def create(self, name, life=90 * DAY, age=timedelta(), act="sign", **more):
        self.ca.rules[name] = (life, age, act)
        self.k("POST", f"{HERE}/certificates", self.spec(name, **more))

    def get(self, name):
        return self.k("GET", f"{HERE}/certificates/{name}")

    def status(self, name):
        return self.get(name).get("status", {})

    def condition(self, name, kind):
        return next((c for c in self.status(name).get("conditions", []) if c["type"] == kind), {}).get("status")

    def ready(self, name, revision=1, before=None, seconds=20):
        """The status once the certificate is Ready, and not being issued, at this revision or a later one. cert-manager writes
        the revision a moment before the new times, so after a renewal the status from before it is needed too."""
        def look():
            s = self.status(name)
            c = {x["type"]: x["status"] for x in s.get("conditions", [])}
            return s if s.get("revision", 0) >= revision and c.get("Ready") == "True" and c.get("Issuing") != "True" and s.get("notAfter") and s["notBefore"] != (before or {}).get("notBefore") else None
        found = until(look, seconds=seconds)
        if not found:
            sys.exit(f"{name} does not become ready: {self.status(name)}\n{self.k.log('cert-manager-controller')[-2500:]}")
        return found

    def renewal(self, name):
        """How long after notBefore the status says that the renewal is due."""
        s = self.ready(name)
        return when(s["renewalTime"]) - when(s["notBefore"]) if s.get("renewalTime") else None

    def secret(self, name):
        data = self.k("GET", f"/api/v1/namespaces/default/secrets/{name}-tls")["data"]
        return data["tls.crt"], data["tls.key"]

    def requests(self, name):
        return [r["metadata"]["name"] for r in self.k("GET", f"{HERE}/certificaterequests")["items"] if r["metadata"]["annotations"]["cert-manager.io/certificate-name"] == name]


def start_cert_manager(k):
    k.apply(OWN_ISSUER)
    k.install("cert-manager.yaml")
    k.apply("apiVersion: v1\nkind: Namespace\nmetadata: {name: cert-manager}\n")
    config = k.home / "controller.json"  # the one address that has no option of its own
    config.write_text(json.dumps({"apiVersion": "controller.config.cert-manager.io/v1alpha1", "kind": "ControllerConfiguration", "healthzListenAddress": f"127.0.0.1:{free_port()}"}))
    k.start("cert-manager-controller", f"--config={config}", f"--kubeconfig={k.home / 'kubeconfig'}", "--leader-elect=false", "--cluster-resource-namespace=cert-manager",
            f"--metrics-listen-address=127.0.0.1:{free_port()}")
    port = free_port()
    k.start("cert-manager-webhook", f"--kubeconfig={k.home / 'kubeconfig'}", f"--secure-port={port}", f"--healthz-port={free_port()}", "--metrics-listen-address=0",
            "--dynamic-serving-ca-secret-namespace=cert-manager", "--dynamic-serving-ca-secret-name=cert-manager-webhook-ca", "--dynamic-serving-dns-names=localhost")

    def authority():
        try:
            return k("GET", "/api/v1/namespaces/cert-manager/secrets/cert-manager-webhook-ca")["data"]["ca.crt"]
        except (Refused, KeyError):
            return None
    bundle = until(authority, seconds=60)
    if not bundle:
        sys.exit(f"cert-manager's webhook does not start: {k.log('cert-manager-webhook')[-1500:]}")
    # As cert-manager's own installation sets it up, but with an address on this machine instead of a Service.
    for kind, path, groups, resources in (("Validating", "validate", ["cert-manager.io", "acme.cert-manager.io"], ["*/*"]), ("Mutating", "mutate", ["cert-manager.io"], ["certificaterequests"])):
        k("POST", f"/apis/admissionregistration.k8s.io/v1/{kind.lower()}webhookconfigurations", {
            "apiVersion": "admissionregistration.k8s.io/v1", "kind": f"{kind}WebhookConfiguration", "metadata": {"name": "cert-manager-webhook"},
            "webhooks": [{"name": "webhook.cert-manager.io", "admissionReviewVersions": ["v1"], "sideEffects": "None", "failurePolicy": "Fail", "matchPolicy": "Equivalent",
                          "clientConfig": {"url": f"https://localhost:{port}/{path}", "caBundle": bundle},
                          "rules": [{"apiGroups": groups, "apiVersions": ["v1"], "operations": ["CREATE", "UPDATE"][:2 if kind == "Validating" else 1], "resources": resources}]}]})

    def asked():
        try:
            k("POST", f"{HERE}/certificates?dryRun=All", {"apiVersion": "cert-manager.io/v1", "kind": "Certificate", "metadata": {"name": "x"}, "spec": {"secretName": "", "issuerRef": {"name": "x"}}})
        except Refused as error:
            return "webhook.cert-manager.io" in str(error) and "denied" in str(error)
    if not until(asked, seconds=60):
        sys.exit("The API server does not ask cert-manager's webhook.")
    k.running()
    version = re.search(r'version="?(v[\d.]+)', k.log("cert-manager-controller"))
    print(f"cert-manager {version[1] if version else ''}: its controller and webhook as local programs.\n")


def times(lab):
    print("The renewal time", flush=True)
    rows = [("nothing set", {}, 90 * DAY, 60 * DAY), ("renewBefore: 720h", {"renewBefore": "720h"}, 90 * DAY, 60 * DAY), ("renewBefore: 360h", {"renewBefore": "360h"}, 90 * DAY, 75 * DAY),
            ("renewBeforePercentage: 25", {"renewBeforePercentage": 25}, 90 * DAY, 67.5 * DAY), ("renewBefore: 10m", {"renewBefore": "10m"}, HOUR, 50 * MINUTE),
            ("renewBeforePercentage: 25", {"renewBeforePercentage": 25}, HOUR, 45 * MINUTE), ("duration: 2160h, but 30 days issued", {"duration": "2160h"}, 30 * DAY, 20 * DAY)]
    for n, (_, more, life, _) in enumerate(rows):
        lab.create(f"time-{n}", life, **more)
    seen = [lab.renewal(f"time-{n}") for n in range(len(rows))]
    check("article", "a 90-day certificate is due at day 60, 60, 75 and 67.5 for the table's four settings", seen[:4] == [r[3] for r in rows[:4]], seen)
    check("article", "a 60-minute one after 50 minutes with renewBefore: 10m, and after 45 with 25 percent", seen[4:6] == [r[3] for r in rows[4:6]], seen)
    check("article", "the issued lifetime counts, not the requested one", seen[6] == rows[6][3], seen)
    show("Lifetime, setting, and when the renewal is due after notBefore:", *(f"{short(r[2]):<8} {r[0]:<36} {short(s)}" for r, s in zip(rows, seen)))


def arrival(lab):
    print("\nWhen the renewal time arrives", flush=True)
    # Issued with an age of 60 days less a few seconds, so that day 60 comes while the test looks on.
    ahead = timedelta(seconds=15)
    first = {}
    for name, more in (("due", {}), ("same-key", {"privateKey": {"rotationPolicy": "Never"}}), ("history", {"revisionHistoryLimit": 3})):
        lab.create(name, 90 * DAY, 60 * DAY - ahead, **more)
    for name in ("due", "same-key", "history"):
        first[name] = (lab.ready(name), *lab.secret(name), lab.requests(name))
        lab.ca.rules[name] = (90 * DAY, timedelta(), "wait")
    lab.ca.rules["same-key"] = lab.ca.rules["history"] = (90 * DAY, timedelta(), "sign")
    due = when(first["due"][0]["renewalTime"])
    check("article", "nothing happens before it: one request, and the certificate stays", now() < due and len(lab.ca.requests("due")) == 1, (now(), due))
    until(lambda: len(lab.ca.requests("due")) > 1, seconds=30)
    second = lab.ca.requests("due")
    late = second[-1] - due
    check("article", "at that time cert-manager makes a new CertificateRequest by itself", len(second) == 2 and timedelta(seconds=-1) <= late < timedelta(seconds=5), (late, second))
    show("The renewal was due, and the new request was there:", f"{due:%H:%M:%S}  and  {second[-1]:%H:%M:%S} (UTC)")
    until(lambda: lab.condition("due", "Issuing"), "True")
    s = lab.status("due")
    check("article", "until it is signed, Issuing is True and the Secret keeps the old certificate and key", lab.condition("due", "Issuing") == "True" and lab.secret("due") == first["due"][1:3], s)
    check("open", "Ready stays True in that time", lab.condition("due", "Ready") == "True", s)
    held = s.get("nextPrivateKeySecretName")
    key = lab.k("GET", f"/api/v1/namespaces/default/secrets/{held}")["data"].get("tls.key") if held else None
    check("open", "the new key waits in a Secret of its own, which status.nextPrivateKeySecretName names", key and key != first["due"][2], s)
    lab.ca.rules["due"] = (90 * DAY, timedelta(), "sign")
    after = lab.ready("due", 2, first["due"][0])
    certificate, new = lab.secret("due")
    public = [lab.k.command("openssl", "pkey", "-pubout", given=base64.b64decode(x).decode())[1] for x in (key, new, first["due"][2])]
    check("article", "once signed, the same Secret holds a new certificate and, by default, a new key: the one that waited", certificate != first["due"][1] and public[0] == public[1] != public[2], (after, public))
    check("article", "notBefore and renewalTime move forward, and the revision goes up by one", when(after["notBefore"]) > when(first["due"][0]["notBefore"]) and when(after["renewalTime"]) - when(after["notBefore"]) == 60 * DAY and after["revision"] == 2, after)
    lab.ready("same-key", 2)
    certificate, same = lab.secret("same-key")
    check("article", "with rotationPolicy: Never the certificate is new and the key stays", certificate != first["same-key"][1] and same == first["same-key"][2])
    lab.ready("history", 2)
    until(lambda: len(lab.requests("due")), 1)
    check("article", "one old request at most is kept by default; revisionHistoryLimit: 3 keeps both", len(lab.requests("due")) == 1 and len(lab.requests("history")) == 2 and lab.requests("due") != first["due"][3], (lab.requests("due"), lab.requests("history")))
    try:
        lab.k("PATCH", f"{HERE}/certificaterequests/{lab.requests('due')[0]}", {"spec": {"duration": "24h0m0s"}}, "application/merge-patch+json")
        said = "accepted"
    except Refused as error:
        said = str(error)
    check("article", "the spec of a CertificateRequest can't be changed", "cannot change spec after creation" in said, said)


def keys(lab):
    print("\nThe key", flush=True)
    lab.create("rsa", privateKey={"algorithm": "RSA"})
    lab.create("ecdsa", privateKey={"algorithm": "ECDSA"})
    lab.create("ed25519", privateKey={"algorithm": "Ed25519"})
    lab.create("fixed", privateKey={"algorithm": "RSA", "rotationPolicy": "Never"})
    found = {}
    for name in ("rsa", "ecdsa", "ed25519"):
        lab.ready(name)
        pem = base64.b64decode(lab.secret(name)[1]).decode()
        _, text = lab.k.command("openssl", "pkey", "-noout", "-text", given=pem)
        found[name] = f"{pem.splitlines()[0].strip('-').replace('BEGIN ', '').lower()}, {text.splitlines()[0].rstrip(':').lower()}"
    check("article", "without a size, an RSA key has 2048 bits; the encoding is PKCS1", "rsa private key" in found["rsa"] and "2048 bit" in found["rsa"], found)
    check("differs", "without a size, an ECDSA key has 384 bits, NOT 256: cert-manager v1.22.0 changed its default", "384 bit" in found["ecdsa"], found)
    show("The keys in the Secrets:", *(f"{n:<8} {t}" for n, t in found.items()))
    lab.ready("fixed")
    before = lab.secret("fixed")
    lab.k("PATCH", f"{HERE}/certificates/fixed", {"spec": {"privateKey": {"algorithm": "ECDSA"}}}, "application/merge-patch+json")

    def events():
        return [f"{e['reason']}: {e['message']}" for e in lab.k("GET", "/api/v1/namespaces/default/events")["items"] if e["involvedObject"]["name"] == "fixed" and e["type"] == "Warning"]
    until(events)
    time.sleep(2)
    check("article", "Never with a key of the wrong kind: a warning, no new certificate, and the Secret stays", events() and lab.secret("fixed") == before and len(lab.ca.requests("fixed")) == 1, events())
    show("The warning:", *events()[:1])


def forced(lab):
    print("\nThe article's certificate, and a forced renewal", flush=True)
    lab.k.apply(STAND_IN)
    code, out = lab.k.command("kubectl", "apply", "-f", "-", given=ARTICLE)
    check("article", "the article's Certificate is accepted as it stands", code == 0, out)
    first = lab.ready("app-example-com")
    check("article", "it is issued for 90 days and due at day 60", when(first["notAfter"]) - when(first["notBefore"]) == 90 * DAY and lab.renewal("app-example-com") == 60 * DAY, first)
    path = "{.status.notBefore}{\"\\n\"}{.status.notAfter}{\"\\n\"}{.status.renewalTime}{\"\\n\"}"
    _, out = lab.k.command("kubectl", "-n", "default", "get", "certificate", "app-example-com", "-o", f"jsonpath={path}")
    check("article", "the article's kubectl command prints the three times", out.split() == [first["notBefore"], first["notAfter"], first["renewalTime"]], out)
    before, requests = lab.secret("app-example-com"), lab.requests("app-example-com")
    time.sleep(1.1)  # the times in a certificate have whole seconds
    code, out = lab.k.command("cmctl", "renew", "app-example-com", "-n", "default")
    second = lab.ready("app-example-com", 2, first)
    after = lab.secret("app-example-com")
    check("article", "cmctl renew makes a new CertificateRequest, although nothing was due", code == 0 and lab.requests("app-example-com") != requests, out)
    show("cmctl renew app-example-com -n default", *out.splitlines())
    check("article", "Ready is True again, and notBefore and renewalTime moved forward", when(second["notBefore"]) > when(first["notBefore"]) and when(second["renewalTime"]) > when(first["renewalTime"]), second)
    check("article", "certificate and key in the Secret are new", after[0] != before[0] and after[1] != before[1])
    code, out = lab.k.command("cmctl", "status", "certificate", "app-example-com", "-n", "default")
    check("article", "cmctl status certificate shows the times and the request", code == 0 and "Renewal Time" in out and "CertificateRequest" in out, out)
    code, out = lab.k.command("kubectl", "-n", "default", "get", "certificaterequest,order,challenge")
    check("open", "an issuer that isn't ACME makes no Order and no Challenge", code == 0 and "certificaterequest" in out and "order.acme" not in out and "challenge.acme" not in out, out)


def failures(lab):
    print("\nWhen issuing fails", flush=True)
    lab.create("fails")
    good = lab.ready("fails")
    secret = lab.secret("fails")
    lab.ca.rules["fails"] = (90 * DAY, timedelta(), "refuse")
    lab.k.command("cmctl", "renew", "fails", "-n", "default")
    s = until(lambda: (s := lab.status("fails")).get("lastFailureTime") and s, seconds=30) or {}
    check("article", "a failed renewal doesn't touch the Secret, and status.lastFailureTime is set", s.get("lastFailureTime") and lab.secret("fails") == secret, s)
    check("open", "Ready stays True after it: only lastFailureTime and Issuing tell", lab.condition("fails", "Ready") == "True" and lab.condition("fails", "Issuing") == "False" and s["notAfter"] == good["notAfter"], s)

    # Seven certificates that never got one, each with another number of failures behind it.
    waits = {1: 1, 2: 2, 3: 4, 4: 8, 5: 16, 6: 32, 7: 32, 9: 32}
    for n in waits:
        lab.create(f"wait-{n}", act="refuse")
    for n in waits:
        until(lambda n=n: lab.status(f"wait-{n}").get("lastFailureTime"))
    lead = timedelta(seconds=6)
    made, tried = {}, {}
    for n, hours in waits.items():
        made[n] = now().replace(microsecond=0) - hours * HOUR + lead
        tried[n] = len(lab.ca.requests(f"wait-{n}"))
        c = lab.get(f"wait-{n}")
        c["status"] |= {"lastFailureTime": stamp(made[n]), "failedIssuanceAttempts": n}
        lab.k("PUT", f"{HERE}/certificates/wait-{n}/status", c)
    until(lambda: all(len(lab.ca.requests(f"wait-{n}")) > tried[n] for n in waits), seconds=40)
    waited = {n: lab.ca.requests(f"wait-{n}")[tried[n]] - made[n] if len(lab.ca.requests(f"wait-{n}")) > tried[n] else None for n in waits}
    check("article", "the wait is 1, 2, 4, 8, 16 and 32 hours after 1 to 6 failures, and stays at 32", all(w and timedelta(seconds=-1) <= w - waits[n] * HOUR < timedelta(seconds=5) for n, w in waited.items()), waited)
    show("From the recorded failure to the next request (this test moved the record back, to a few seconds before the wait ends):",
         *(f"{n} failed: {str(timedelta(seconds=round(w.total_seconds()))) if w else 'no request'}" for n, w in waited.items()))
    s = until(lambda: (s := lab.status("wait-3")).get("failedIssuanceAttempts") == 4 and s) or lab.status("wait-3")
    check("article", "each further failure counts up, so the next wait is twice as long", s.get("failedIssuanceAttempts") == 4, s)

    lab.ca.rules["wait-5"] = (90 * DAY, timedelta(), "sign")
    until(lambda: lab.status("wait-5").get("failedIssuanceAttempts"), 6)
    lab.k.command("cmctl", "renew", "wait-5", "-n", "default")
    s = lab.ready("wait-5")
    check("open", "cmctl renew doesn't wait: with 6 failures and 32 hours to go, it tries at once", s["revision"] == 1, s)
    check("article", "a success clears lastFailureTime", "lastFailureTime" not in s, s)
    check("open", "and the number of failures", "failedIssuanceAttempts" not in s, s)


def trap(lab):
    print("\nrenewBefore and a shorter certificate", flush=True)
    lab.create("shorter", 20 * DAY, renewBefore="720h")
    lab.create("equal", 30 * DAY, renewBefore="720h")
    lab.create("just-longer", 30 * DAY + timedelta(seconds=3), renewBefore="720h")
    started = time.monotonic()
    due = {n: lab.renewal(n) for n in ("shorter", "equal")}
    until(lambda: len(lab.ca.requests("just-longer")) >= 4, seconds=40)
    took, loop = time.monotonic() - started, len(lab.ca.requests("just-longer"))
    calm = {n: len(lab.ca.requests(n)) for n in due}
    check("differs", "a certificate as short as renewBefore, or shorter, is NOT due at once: renewBefore is ignored and 1/3 applies", due == {"shorter": 20 * DAY * 2 / 3, "equal": 20 * DAY} and set(calm.values()) == {1}, (due, calm))
    show("With renewBefore: 720h (30 days), the renewal is due after notBefore:", f"20 days issued: {short(due['shorter'])}", f"30 days issued: {short(due['equal'])}")
    check("open", "the loop is real when the certificate lives only a little longer than renewBefore", loop >= 4, loop)
    show("A certificate that lives 3 seconds longer than renewBefore:", f"{loop} requests in {took:.0f} s")
    lab.k("DELETE", f"{HERE}/certificates/just-longer")


def limits(lab):
    print("\nWhat cert-manager refuses", flush=True)

    def said(**more):
        try:
            lab.k("POST", f"{HERE}/certificates?dryRun=All", lab.spec("limit", **more))
            return "accepted"
        except Refused as error:
            return re.sub(r"^.*denied the request: ", "", str(error))
    cases = {"duration: 59m": {"duration": "59m", "renewBefore": "10m"}, "renewBefore: 4m": {"renewBefore": "4m"}, "renewBeforePercentage: 0": {"renewBeforePercentage": 0}, "renewBeforePercentage: 100": {"renewBeforePercentage": 100},
             "both renewBefore fields": {"renewBefore": "720h", "renewBeforePercentage": 25}, "no name at all": {"dnsNames": []}, "renewBefore: 90 days of 90": {"duration": "2160h", "renewBefore": "2160h"}}
    answers = {n: said(**more) for n, more in cases.items()}
    check("article", "a duration under 1 hour, a renewBefore under 5 minutes, 0 and 100 percent, both fields together, no name", "accepted" not in list(answers.values())[:6], answers)
    check("article", "the limits themselves are accepted: 1 hour, 5 minutes, 1 and 99 percent",
          [said(duration="1h", renewBefore="5m"), said(renewBeforePercentage=1), said(renewBeforePercentage=99)] == ["accepted"] * 3)
    check("open", "a renewBefore as long as the requested duration is refused too, so the trap needs an issuer that shortens", answers["renewBefore: 90 days of 90"] != "accepted", answers)
    show("The answers:", *(f"{n}: {a}"[:200] for n, a in answers.items()))


def windows(lab):
    print("\nRenewal windows", flush=True)
    start = now().replace(microsecond=0)
    lab.create("off", 90 * DAY, 60 * DAY + HOUR, renewal={"policy": "Disabled"})
    s = lab.ready("off")
    time.sleep(3)
    check("article", "policy: Disabled leaves renewalTime empty, and a certificate past day 60 isn't renewed", "renewalTime" not in s and len(lab.ca.requests("off")) == 1, s)
    # Due at day 60. One window opens each day at the hour three hours after that moment, for one hour.
    opens = (start + 3 * HOUR).hour
    lab.create("daily", 90 * DAY, renewal={"policy": "RenewBefore", "windows": [{"cron": f"0 {opens} * * *", "windowDuration": "1h"}]})
    s = lab.ready("daily")
    due, plain = when(s["renewalTime"]), when(s["notBefore"]) + 60 * DAY
    check("article", "a window moves the renewal into itself", due.hour == opens and abs(due - plain) < DAY, s)
    show(f"A daily window at {opens:02d}:00 UTC for an hour. Due without it, and with it:", f"{plain:%Y-%m-%d %H:%M}  and  {due:%Y-%m-%d %H:%M}")
    check("article", "never earlier than the calculated time: the next window is taken, not the last one before", plain <= due, (due, plain))
    # A window once a year, ten days before this certificate begins: none opens while it lives. Day 60 comes while the test looks on.
    never = start - 70 * DAY
    lab.create("no-window", 90 * DAY, 60 * DAY - timedelta(seconds=6), renewal={"policy": "RenewBefore", "windows": [{"cron": f"0 0 {never.day} {never.month} *", "windowDuration": "1h"}]})
    s = until(lambda: (s := lab.status("no-window")).get("renewalTime") and s) or {}
    due = when(s["renewalTime"])
    lab.ca.rules["no-window"] = (90 * DAY, timedelta(), "sign")
    ready = until(lambda: next((c for c in lab.status("no-window")["conditions"] if c["type"] == "Ready" and c["reason"] == "WindowError"), None), seconds=5)
    again = until(lambda: len(lab.ca.requests("no-window")) > 1)
    late = lab.ca.requests("no-window")[-1] - due
    check("article", "if no window opens in time, it renews at the calculated time, day 60", due - when(s["notBefore"]) == 60 * DAY and again and timedelta(seconds=-1) <= late < timedelta(seconds=5), (s, late))
    check("open", "but Ready is False from the first day, with the reason WindowError, although the certificate is good", ready and ready["status"] == "False", lab.status("no-window"))
    show("What Ready says:", f"{ready['reason']}: {ready['message']}" if ready else "nothing")
    answers = []
    for window in ({"cron": "0 2 * * *", "windowDuration": "2 hours"}, {"windowDuration": "2h"}, {"cron": "0 2 * * *"}, {"cron": "0 2 * * *", "windowDuration": "2h", "timezone": "Mars/Base"}):
        try:
            lab.k("POST", f"{HERE}/certificates?dryRun=All", lab.spec("window", renewal={"policy": "RenewBefore", "windows": [window]}))
            answers.append("accepted")
        except Refused as error:
            answers.append(str(error))
    check("article", "refused: a windowDuration such as \"2 hours\", no cron, no windowDuration, an unknown time zone", "accepted" not in answers, answers)


with Cluster("bin/cert-manager-controller", "bin/cert-manager-webhook", "bin/cmctl", "crds/cert-manager.yaml") as k:
    start_cert_manager(k)
    lab = Lab(k)
    lab.ca.start()
    for part in (times, arrival, keys, forced, failures, trap, limits, windows):
        if not sys.argv[1:] or part.__name__ in sys.argv[1:]:
            part(lab)
finish("Let's Encrypt or any ACME issuer, so no Order, Challenge or rate limit; whether a web server or Istio loads the new Secret; an upgrade from a version",
       "before v1.18; the Helm value for the longest wait. The certificates were signed by this test and by a CA inside it, and hours were not waited for.")
