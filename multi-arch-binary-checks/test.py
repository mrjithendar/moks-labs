"""The checks of the article on multi-arch images that need no container: the ELF header, the list of platforms, the search
for a fixed architecture. The binaries are two builds of one small Go program; the image index is made up.

"article": the article states it. "open": the article doesn't say, and this run answers it.
"""
import json
import os
import platform
import subprocess
import sys
import tempfile
from pathlib import Path

WORK = Path(tempfile.mkdtemp())
ENV = {**os.environ, "GOTOOLCHAIN": "local", "GOPROXY": "off", "GOFLAGS": "-mod=mod", "CGO_ENABLED": "0", "GOTELEMETRY": "off"}
MACHINES = {"amd64": "3e 00", "arm64": "b7 00"}
FILTER = r'[.manifests[]?.platform | select(. != null and .os != "unknown") | "\(.os)/\(.architecture)"] | sort | join(" ")'
failed = 0


def check(kind, words, ok, seen=""):
    global failed
    failed += not ok
    print(f"{'ok    ' if ok else 'NOT OK'}  {kind:<8} {words}" + ("" if ok else f"\n        seen: {str(seen)[-600:]!r}"))


def run(*command, **extra):
    r = subprocess.run([str(c) for c in command], cwd=WORK, env={**ENV, **extra}, capture_output=True, text=True, timeout=600)
    return r.returncode, r.stdout.strip(), r.stderr.strip()


def machine(file):
    """The article's own command."""
    return run("od", "-An", "-tx1", "-j18", "-N2", file)[1]


def platforms(manifest):
    r = subprocess.run(["jq", "-r", FILTER], input=json.dumps(manifest), capture_output=True, text=True, timeout=60)
    return r.stdout.strip()


print(f"{run('go', 'version')[1]}, on {platform.machine()}")

print("\nThe ELF header")
(WORK / "go.mod").write_text("module probe\n\ngo 1.21\n")
(WORK / "main.go").write_text('package main\n\nimport (\n\t"fmt"\n\t"runtime"\n)\n\nfunc main() { fmt.Println(runtime.GOARCH) }\n')
for arch in MACHINES:
    code, out, err = run("go", "build", "-o", f"probe-{arch}", ".", GOOS="linux", GOARCH=arch)
    if code:
        sys.exit(f"go build for {arch} failed: {err}")
seen = {arch: machine(f"probe-{arch}") for arch in MACHINES}
print("".join(f"        od -An -tx1 -j18 -N2 probe-{arch}: {b}\n" for arch, b in seen.items()), end="")
check("article", "the two bytes at offset 18 differ between the builds: 3e 00 for amd64, b7 00 for arm64", seen == MACHINES, seen)
mine = {"x86_64": "amd64", "aarch64": "arm64"}[platform.machine()]
other = next(arch for arch in MACHINES if arch != mine)
check("article", "/bin/ls of this machine has the bytes of this machine", machine("/bin/ls") == MACHINES[mine], machine("/bin/ls"))
(WORK / f"tool-linux-{mine}").write_bytes((WORK / f"probe-{other}").read_bytes())
check("article", f"a file named {mine} that holds an {other} binary: the bytes tell the truth", machine(f"tool-linux-{mine}") == MACHINES[other], machine(f"tool-linux-{mine}"))

print("\nStarting them")
code, out, err = run(f"./probe-{mine}")
check("article", f"the {mine} build starts here", (code, out) == (0, mine), (code, out, err))
code, out, err = run("bash", "-c", f"./probe-{other}")
if out == other:
    check("article", f"the {other} build starts too: this machine's kernel has an emulator registered for it", code == 0, (code, out, err))
else:
    print(f"        {err.replace('bash: line 1: ', '')}")
    check("article", f"the {other} build doesn't: exec format error, and the shell ends with 126", code == 126 and "exec format error" in err.lower(), (code, out, err))

print("\nThe platforms of a base image, from a made-up index")


def entry(os_, architecture, **more):
    return {"mediaType": "application/vnd.oci.image.manifest.v1+json", "platform": {"os": os_, "architecture": architecture, **more}}


both = {"manifests": [entry("linux", "amd64"), entry("linux", "arm64"), entry("unknown", "unknown"), entry("unknown", "unknown")]}
check("article", "the jq filter lists linux/amd64 linux/arm64 and leaves the two attestations out", platforms(both) == "linux/amd64 linux/arm64", platforms(both))
only = {"manifests": [entry("linux", "amd64"), entry("unknown", "unknown")]}
check("article", "an index of two entries with one real platform shows as linux/amd64 alone; a count would say 2", platforms(only) == "linux/amd64" and len(only["manifests"]) == 2, platforms(only))
single = {"mediaType": "application/vnd.oci.image.manifest.v1+json", "digest": "sha256:made-up", "size": 1}
check("open", "an image without an index gives an empty line, not an error: empty means one platform, unknown which", platforms(single) == "", platforms(single))
variants = {"manifests": [entry("linux", "arm", variant="v6"), entry("linux", "arm", variant="v7")]}
check("open", "the filter drops the variant: arm/v6 and arm/v7 both show as linux/arm", platforms(variants) == "linux/arm linux/arm", platforms(variants))

print("\nThe search for a fixed architecture")
LINES = {
    "RUN curl -fsSLO https://downloads.example.com/tool-linux-amd64.tar.gz": True,
    "RUN wget https://downloads.example.com/tool-Linux-x86_64.tar.gz": True,
    "ARG TARGETARCH": False,
    "RUN curl -fsSLO https://downloads.example.com/node-linux-x64.tar.xz": False,
    "RUN curl -fsSLO https://downloads.example.com/tool-linux-64bit.zip": False,
}
(WORK / "Dockerfile").write_text("".join(f"{line}\n" for line in LINES))
hits = [int(line.split(":")[0]) for line in run("grep", "-nEi", "amd64|x86_64|arm64|aarch64", "Dockerfile")[1].splitlines()]
check("article", "the grep finds amd64 and x86_64, in any case", hits[:2] == [1, 2], hits)
check("open", "it misses names like linux-x64, which Node.js uses, and 64bit: add x64|64bit", hits == [1, 2], hits)
hits = [int(line.split(":")[0]) for line in run("grep", "-nEi", "amd64|x86_64|x64|64bit|arm64|aarch64", "Dockerfile")[1].splitlines()]
check("open", "with those two added it finds all four downloads, and still not TARGETARCH", hits == [1, 2, 4, 5], hits)

print(f"\n{failed} of the checks differ" if failed else "\nEvery check matches")
print("Not tested: BuildKit, buildx, docker run --platform, QEMU, and any real image.")
sys.exit(bool(failed))
