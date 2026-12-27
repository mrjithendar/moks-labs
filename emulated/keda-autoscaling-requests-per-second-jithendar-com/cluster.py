"""A small Kubernetes for one test: etcd and kube-apiserver, as two programs on 127.0.0.1. The same file is in every test that
uses it, because a test sees only its own folder. The programs are downloaded for the run (programs.py) into a temporary
folder, which is removed at the end with everything else in it. There is no node, kubelet, scheduler or container: objects are stored,
checked and served, and nothing runs because of them. A controller that a test starts is one more local program."""
import json
import os
import secrets
import shutil
import signal
import socket
import ssl
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

import programs

failed = differs = 0


def check(kind, words, ok, seen=""):
    """"article": the article states it. "open": the article leaves it open. "differs": this run contradicts the article."""
    global failed, differs
    failed += not ok
    differs += kind == "differs"
    print(f"{'ok    ' if ok else 'NOT OK'}  {kind:<8} {words}" + ("" if ok else f"\n        seen: {str(seen)[-1200:]!r}"), flush=True)


def show(title, *lines):
    print(f"        {title}")
    print("".join(f"        | {line}\n" for line in lines), end="", flush=True)


def until(read, wanted=None, seconds=30):
    """What read() gives once it is what is wanted (anything true, when nothing is named), or after that many seconds."""
    end = time.monotonic() + seconds
    while not ((value := read()) if wanted is None else (value := read()) == wanted) and time.monotonic() < end:
        time.sleep(0.1)
    return value


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class Refused(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


class Cluster:
    """With the names of the files that the test needs beside the API server, as programs.py lists them."""
    def __init__(self, *needs):
        self.needs = ("bin/etcd", "bin/kube-apiserver", *needs)

    def __enter__(self):
        self.home = Path(tempfile.mkdtemp())
        self.tools = self.home / "tools"
        self.programs, self.token = [], secrets.token_hex(16)
        try:
            self.tools.mkdir()
            programs.get(self.tools, *self.needs)
            print("Downloaded for this run, each against a fixed SHA-256, and removed at its end: " + ", ".join(Path(n).name for n in self.needs) + ".")
            return self.begin()
        except (OSError, ValueError) as error:
            self.__exit__()
            sys.exit(f"The test could not start: {error}")
        except BaseException:
            self.__exit__()
            raise

    def begin(self):
        self.env = {**os.environ, "PATH": f"{self.tools / 'bin'}:{os.environ['PATH']}", "HOME": str(self.home), "KUBECONFIG": str(self.home / "kubeconfig")}
        store, peer, port = (free_port() for _ in range(3))
        (self.home / "tokens").write_text(f"{self.token},lab,lab,system:masters\n")
        self.command("openssl", "genrsa", "-out", str(self.home / "accounts.key"), "2048")
        self.start("etcd", "--data-dir", str(self.home / "etcd"), "--listen-client-urls", f"http://127.0.0.1:{store}", "--advertise-client-urls", f"http://127.0.0.1:{store}",
                   "--listen-peer-urls", f"http://127.0.0.1:{peer}", "--initial-advertise-peer-urls", f"http://127.0.0.1:{peer}", "--initial-cluster", f"default=http://127.0.0.1:{peer}")
        self.start("kube-apiserver", f"--etcd-servers=http://127.0.0.1:{store}", "--bind-address=127.0.0.1", f"--secure-port={port}", f"--cert-dir={self.home / 'certs'}",
                   f"--token-auth-file={self.home / 'tokens'}", "--authorization-mode=RBAC", "--service-account-issuer=https://localhost", f"--service-account-key-file={self.home / 'accounts.key'}",
                   f"--service-account-signing-key-file={self.home / 'accounts.key'}", "--service-cluster-ip-range=10.96.0.0/24", "--disable-admission-plugins=ServiceAccount")
        ca = self.home / "certs/apiserver.crt"
        self.url = f"https://127.0.0.1:{port}"
        (self.home / "kubeconfig").write_text(json.dumps({
            "apiVersion": "v1", "kind": "Config", "current-context": "lab", "contexts": [{"name": "lab", "context": {"cluster": "lab", "user": "lab"}}],
            "clusters": [{"name": "lab", "cluster": {"server": self.url, "certificate-authority": str(ca)}}], "users": [{"name": "lab", "user": {"token": self.token}}]}))
        if not until(self.ready, seconds=90):
            sys.exit("The API server does not start:\n" + "\n".join(self.log(n)[-1500:] for n in ("etcd", "kube-apiserver")))
        version = self("GET", "/version")["gitVersion"]
        print(f"Kubernetes {version}: an API server and its store on this machine, without nodes or containers.")
        return self

    def ready(self):
        ca = self.home / "certs/apiserver.crt"
        if not ca.exists():
            return False
        try:
            tls = urllib.request.HTTPSHandler(context=ssl.create_default_context(cafile=str(ca)))
            self.web = urllib.request.build_opener(urllib.request.ProxyHandler({}), tls)  # never through a proxy
            return self("GET", "/readyz") == "ok"
        except (OSError, ssl.SSLError, Refused):
            return False

    def start(self, name, *args, env=None, folder=None):
        """Starts one of the downloaded programs. Its output goes to a log of its own."""
        with (self.home / f"{name}.log").open("w") as log:
            p = subprocess.Popen([str(self.tools / "bin" / name), *args], cwd=folder or self.home, env={**self.env, **(env or {})}, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
        self.programs.append(p)
        return p

    def running(self):
        """Ends the test if a program has stopped, with the end of its log."""
        for p in self.programs:
            if p.poll() is not None:
                name = Path(p.args[0]).name
                sys.exit(f"{name} stopped:\n{self.log(name)[-1500:]}")

    def log(self, name):
        return (self.home / f"{name}.log").read_text(errors="replace")

    def command(self, *args, given=None):
        """One command as a reader would type it: its exit code and what it prints."""
        r = subprocess.run(args, env=self.env, input=given, capture_output=True, text=True, timeout=120)
        return r.returncode, (r.stdout + r.stderr).strip()

    def __call__(self, method, path, body=None, kind="application/json"):
        """One request to the API server. Refused when it says no."""
        request = urllib.request.Request(self.url + path, method=method, data=None if body is None else json.dumps(body).encode(),
                                         headers={"Authorization": f"Bearer {self.token}", "Content-Type": kind, "Accept": "application/json"})
        try:
            with self.web.open(request, timeout=30) as answer:
                text = answer.read().decode()
        except urllib.error.HTTPError as error:
            text = error.read().decode()
            try:
                text = json.loads(text)["message"]
            except (ValueError, KeyError):
                pass
            raise Refused(error.code, text) from None
        return json.loads(text) if text.startswith(("{", "[")) else text

    def apply(self, text):
        code, out = self.command("kubectl", "apply", "--server-side", "-f", "-", given=text if isinstance(text, str) else json.dumps(text))
        if code:
            raise Refused(code, out)
        return out

    def install(self, *names):
        """The downloaded CRDs, and the wait until the API server serves them."""
        for name in names:
            code, out = self.command("kubectl", "apply", "--server-side", "-f", str(self.tools / "crds" / name))
            if code:
                sys.exit(f"{name}: {out[-1500:]}")
        self.command("kubectl", "wait", "--for=condition=Established", "crd", "--all", "--timeout=60s")

    def __exit__(self, *_):
        for p in reversed(self.programs):
            try:
                os.killpg(p.pid, signal.SIGKILL)  # with whatever it started itself
            except ProcessLookupError:
                pass
            p.wait()
        self.programs = []
        shutil.rmtree(self.home, ignore_errors=True)


def finish(*untested):
    print("\nNot tested: " + " ".join(untested))
    print(f"{'Every check is as expected.' if not failed else f'{failed} not as expected.'}" + (f" In {differs} of them the article says something else: look for \"differs\"." if differs else ""))
    sys.exit(1 if failed else 0)
