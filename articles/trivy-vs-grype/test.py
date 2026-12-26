import json, os, subprocess, sys, tempfile

# compare.py is copied from the article (only de-indented). Reports are made-up data.
SCRIPT = r'''import json, re

def key(cve, name, version):
    return cve, name, re.sub(r"^(go|v|0:)(?=\d)", "", version)

trivy = {key(v["VulnerabilityID"], v["PkgName"], v["InstalledVersion"])
         for r in json.load(open("trivy.json")).get("Results", [])
         for v in r.get("Vulnerabilities", [])}
grype = {key(m["vulnerability"]["id"], m["artifact"]["name"], m["artifact"]["version"])
         for m in json.load(open("grype.json"))["matches"]}

print("both:", len(trivy & grype), " only Trivy:", len(trivy - grype), " only Grype:", len(grype - trivy))
for tool, findings in (("trivy", trivy - grype), ("grype", grype - trivy)):
    for cve, name, version in sorted(findings):
        print(tool, cve, name, version, sep="\t")
'''

fail = False


def check(desc, got, want):
    global fail
    if got == want:
        print("ok:", desc)
    else:
        fail = True
        print("NOT OK:", desc)
        print("   expected:", repr(want))
        print("   got:     ", repr(got))


def tv(cve, name, ver):
    return {"VulnerabilityID": cve, "PkgName": name, "InstalledVersion": ver}


def gm(i, name, ver):
    return {"vulnerability": {"id": i}, "artifact": {"name": name, "version": ver}}


def run(trivy_doc, grype_doc):
    d = tempfile.mkdtemp(dir=os.environ.get("TMPDIR"))
    with open(os.path.join(d, "compare.py"), "w") as f:
        f.write(SCRIPT)
    with open(os.path.join(d, "trivy.json"), "w") as f:
        json.dump(trivy_doc, f)
    with open(os.path.join(d, "grype.json"), "w") as f:
        json.dump(grype_doc, f)
    p = subprocess.run([sys.executable, "compare.py"], cwd=d, capture_output=True, text=True, timeout=30)
    return p.stdout.splitlines(), p.returncode, p.stderr


print("python", sys.version.split()[0])

# 1. version prefixes
t = {"Results": [{"Vulnerabilities": [tv("CVE-2024-0001", "stdlib", "1.22.1"), tv("CVE-2024-0002", "foo", "2.0.0"), tv("CVE-2024-0003", "curl", "7.88.1-10")]}]}
g = {"matches": [gm("CVE-2024-0001", "stdlib", "go1.22.1"), gm("CVE-2024-0002", "foo", "v2.0.0"), gm("CVE-2024-0003", "curl", "0:7.88.1-10")]}
out, rc, err = run(t, g)
check("prefixes go, v and 0: are removed so the same finding matches (both: 3, no differences)", (out, rc), (["both: 3  only Trivy: 0  only Grype: 0"], 0))

# 2. rows counted once
t = {"Results": [{"Vulnerabilities": [tv("CVE-2024-0001", "stdlib", "1.22.1")]},
                 {"Vulnerabilities": [tv("CVE-2024-0001", "stdlib", "1.22.1")]},
                 {"Vulnerabilities": [tv("CVE-2024-0001", "stdlib", "1.22.1")]}]}
g = {"matches": [gm("CVE-2024-0001", "stdlib", "1.22.1")] * 4}
out, rc, err = run(t, g)
check("the same finding in many rows is counted once", out, ["both: 1  only Trivy: 0  only Grype: 0"])

# 3. multi-CVE vendor advisory not split; output lines and order
t = {"Results": [{"Vulnerabilities": [
    tv("CVE-2024-0003", "zlib", "1:1.2.13"),
    tv("CVE-2023-2222", "libfoo", "1.0"),
    tv("CVE-2023-1111", "libfoo", "1.0"),
    tv("CVE-2024-0001", "openssl", "3.0.11-1")]}]}
g = {"matches": [gm("ALAS2023-2023-100", "libfoo", "1.0"),
                 gm("GHSA-aaaa-bbbb-cccc", "pkg", "1.0.0"),
                 gm("CVE-2024-0001", "openssl", "3.0.11-1")]}
out, rc, err = run(t, g)
want = ["both: 1  only Trivy: 3  only Grype: 2",
        "trivy\tCVE-2023-1111\tlibfoo\t1.0",
        "trivy\tCVE-2023-2222\tlibfoo\t1.0",
        "trivy\tCVE-2024-0003\tzlib\t1:1.2.13",
        "grype\tALAS2023-2023-100\tlibfoo\t1.0",
        "grype\tGHSA-aaaa-bbbb-cccc\tpkg\t1.0.0"]
check("a vendor advisory with several CVEs is not split: its CVEs and the advisory ID show as differences; lines are tab separated, tool first, sorted, Trivy before Grype", out, want)

# 4. missing keys
t = {"Results": [{"Target": "x"}, {"Vulnerabilities": [tv("CVE-2024-0001", "a", "1")]}]}
g = {"matches": []}
out, rc, err = run(t, g)
check("a result without Vulnerabilities is skipped without error", (out, rc), (["both: 0  only Trivy: 1  only Grype: 0", "trivy\tCVE-2024-0001\ta\t1"], 0))
out, rc, err = run({}, {"matches": []})
check("a Trivy report with no Results gives zero counts", (out, rc), (["both: 0  only Trivy: 0  only Grype: 0"], 0))

# 5. different package name does not match
t = {"Results": [{"Vulnerabilities": [tv("CVE-2024-0001", "libssl3t64", "3.0")]}]}
g = {"matches": [gm("CVE-2024-0001", "openssl", "3.0")]}
out, rc, err = run(t, g)
check("same CVE under a different package name is a difference (key includes package name)", out[0], "both: 0  only Trivy: 1  only Grype: 1")

sys.exit(1 if fail else 0)
