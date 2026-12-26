#!/usr/bin/env python3
"""Gets the programs of the small Kubernetes that some tests start: an API server without nodes, cert-manager and Istio.

  sudo python3 -I checks/kubernetes.py [FOLDER]     FOLDER is /var/lib/desktop/lab-kubernetes when left out

It downloads what is missing, checks each file against the SHA-256 below before anything is taken out of it, and removes what
is no longer listed. Nothing is started and nothing is put into PATH. About 350 MB to download, and 750 MB on the disk.

The lab desktop has the same file (k8s-deployments, ubuntu-desktop-tools/lab-kubernetes.py). A version changes there first,
then here. Linux on x86-64 only. Standard library only.
"""
import hashlib
import json
import shutil
import sys
import tarfile
import tempfile
import urllib.request
from pathlib import Path

KUBERNETES, ETCD, CERT_MANAGER, CMCTL, GATEWAY_API, ISTIO = "v1.37.4", "v3.6.7", "v1.22.0", "v2.7.0", "v1.6.1", "1.32.2"
GITHUB = "https://github.com"
# (SHA-256, address, {the file here: the file inside the archive}). None: the download is the file. An address that starts
# with image: is one layer of an image in a public registry, and its SHA-256 is the layer's own name there.
FILES = [
    ("e577946745b75dde78963ea034a0bc5928226af7be96523cc6ce1e0bac134715", f"https://dl.k8s.io/release/{KUBERNETES}/bin/linux/amd64/kube-apiserver", {"bin/kube-apiserver": None}),
    ("cf8af880c5a01ee5363cefa14a3e0cb7e5308dcf4ed17a6973099c9a7aee5a9a", f"{GITHUB}/etcd-io/etcd/releases/download/{ETCD}/etcd-{ETCD}-linux-amd64.tar.gz", {"bin/etcd": f"etcd-{ETCD}-linux-amd64/etcd"}),
    ("176cc64b25b0fe068bc2e5f474d29e0e2f11114d1cc9e313dd5e5035be48cf1c", f"{GITHUB}/cert-manager/cert-manager/releases/download/{CERT_MANAGER}/cert-manager.crds.yaml", {"crds/cert-manager.yaml": None}),
    ("d6eddda2b2357183f80596e7cc6e9ec2a385feb1fe1f88511131e1ef24191b47", f"{GITHUB}/cert-manager/cmctl/releases/download/{CMCTL}/cmctl_linux_amd64", {"bin/cmctl": None}),
    ("24d931f22abd8e40c973264319ead7cfa09d0fb7716b7ab1ee2ff174cb063a73", f"{GITHUB}/kubernetes-sigs/gateway-api/releases/download/{GATEWAY_API}/standard-install.yaml", {"crds/gateway-api.yaml": None}),
    # cert-manager and Istio publish these programs as images only. From the amd64 images of the versions above (Istio's tag
    # is 1.32.2-distroless), the one layer that holds the program.
    ("e1620f9dd5eaf47a993cee6b671bdb2ff1912bbe0c06a8d5772b5c7f6511e541", "image:quay.io/jetstack/cert-manager-controller", {"bin/cert-manager-controller": "app/cmd/controller/controller"}),
    ("8da21b4ecdb1523261a29e5392980cbc06a21b66e632502831330d9950b81fa6", "image:quay.io/jetstack/cert-manager-webhook", {"bin/cert-manager-webhook": "app/cmd/webhook/webhook"}),
    ("911edaf31a89100a26b6c05cd53a28ce4951c15b5dabfac64200aabef31c0d92", "image:docker.io/istio/istioctl", {"bin/istioctl": "usr/local/bin/istioctl"}),
    ("0a0da0b7a44096662938d290ce0afa70dc0b8b967b4d0054337bbee75dba64f7", "image:docker.io/istio/pilot", {"bin/pilot-discovery": "usr/local/bin/pilot-discovery"}),
    ("d14e8722f83df20965a5d2eb08956cee5f94e76c92e6596f26c07cb41a88da07", "image:docker.io/istio/proxyv2", {"bin/pilot-agent": "usr/local/bin/pilot-agent"}),
    ("1a3ff8ce031b0137c33e59d4bd3d34cecb2373d47515cc699cde06b0b2bd6685", "image:docker.io/istio/proxyv2", {"bin/envoy": "usr/local/bin/envoy"}),
    ("04facdd09dbe4014769d0d6caae3d98aeee6f6e602f367d212996a5fac44c338", "image:docker.io/istio/proxyv2", {"istio/envoy_bootstrap_tmpl.json": "var/lib/istio/envoy/envoy_bootstrap_tmpl.json"}),
]
# Where each registry hands out its pass for everyone, and its address.
REGISTRIES = {"docker.io": ("https://auth.docker.io/token?service=registry.docker.io", "https://registry-1.docker.io"),
              "quay.io": ("https://quay.io/v2/auth?service=quay.io", "https://quay.io")}


def download(address, wanted, file):
    if not address.startswith("image:"):
        request = urllib.request.Request(address, headers={"User-Agent": "lab-kubernetes"})
    else:
        host, image = address.removeprefix("image:").split("/", 1)
        login, registry = REGISTRIES[host]
        with urllib.request.urlopen(f"{login}&scope=repository:{image}:pull", timeout=60) as answer:
            login = json.load(answer)["token"]
        request = urllib.request.Request(f"{registry}/v2/{image}/blobs/sha256:{wanted}", headers={"User-Agent": "lab-kubernetes"})
        # For the registry only: the storage that it sends us on to refuses a request with a second pass.
        request.add_unredirected_header("Authorization", f"Bearer {login}")
    for attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=120) as answer, file.open("wb") as out:
                shutil.copyfileobj(answer, out)
            break
        except OSError as error:
            if attempt == 2:
                raise ValueError(f"could not be downloaded ({error})") from None
    with file.open("rb") as f:
        found = hashlib.file_digest(f, "sha256").hexdigest()
    if found != wanted:
        raise ValueError(f"has SHA-256 {found}, not {wanted or 'one that is listed'}")


def put(place, address, wanted, targets):
    """Downloads one entry of FILES and puts its files in their places, each whole or not at all."""
    with tempfile.TemporaryDirectory(dir=place, prefix=".new-") as tmp:
        file = Path(tmp) / "download"
        download(address, wanted, file)
        for target, member in targets.items():
            new = Path(tmp) / "file"
            if member is None:
                shutil.copyfile(file, new)
            else:
                with tarfile.open(file) as archive, archive.extractfile(member) as packed, new.open("wb") as out:
                    shutil.copyfileobj(packed, out)
            new.chmod(0o755 if target.startswith("bin/") else 0o644)
            (place / target).parent.mkdir(mode=0o755, exist_ok=True)
            new.replace(place / target)


def main(place):
    place.mkdir(parents=True, exist_ok=True)
    note = place / "installed.json"
    have = json.loads(note.read_text()) if note.exists() else {}
    listed = {target: wanted for wanted, _, targets in FILES for target in targets}
    for target in [t for t, sum_ in have.items() if listed.get(t) != sum_]:
        (place / target).unlink(missing_ok=True)
        del have[target]
    wrong = []
    for wanted, address, targets in FILES:
        if all(have.get(t) == wanted and (place / t).is_file() for t in targets):
            continue
        try:
            put(place, address, wanted, targets)
        except (ValueError, KeyError, OSError) as error:  # KeyError: the archive has no such file
            wrong.append(f"{address}: {error}")
            continue
        have |= dict.fromkeys(targets, wanted)
        note.write_text(json.dumps(have, indent=1))
        print(f"{', '.join(targets)}: downloaded", flush=True)
    if wrong:
        sys.exit("\n".join(wrong))
    print(f"The small Kubernetes: {KUBERNETES}, etcd {ETCD}, cert-manager {CERT_MANAGER}, Istio {ISTIO}, Gateway API {GATEWAY_API}")


if __name__ == "__main__":
    if len(sys.argv) > 2 or sys.argv[1:2] in (["-h"], ["--help"]):
        sys.exit(__doc__)
    main(Path(sys.argv[1] if sys.argv[1:] else "/var/lib/desktop/lab-kubernetes"))
