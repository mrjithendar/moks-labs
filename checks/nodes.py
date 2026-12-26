"""An emulated Kubernetes for one test: a real control plane, and nodes and pods that are only records.

The API server, its store, the controller manager and the scheduler are the published programs (cluster.py starts them on
127.0.0.1). KWOK plays the kubelets: it says that a node is ready, and that a pod runs, finishes, fails or never gets ready.
So whatever the control plane decides is real: which pod is made, where it goes, what waits, what is refused. Nothing runs
inside a pod: no image is fetched, no command, probe or limit is tried, no request reaches a pod, and no network rule holds.
A test that uses this says so in its title, and claims nothing about what a container does.

What a pod does is the test's choice, by an annotation in its template:
  lab.example.com/outcome: never-ready    it runs and never gets ready
  lab.example.com/outcome: fails          a Job's pod ends with exit code 1
Without one, a pod is ready after about a second, and a Job's pod then ends well.

ArgoCD adds Argo CD's own controller and repository server, as programs, with a Git repository in the test's folder.

The same file is in every test that uses it, because a test sees only its own folder. Standard library only.
"""
import base64
import json
import subprocess
import sys
import time

import programs
from cluster import Cluster, Refused, free_port, until

KWOK, ARGO_CD = "v0.8.0", "v3.6.7"
DL, GITHUB = f"https://dl.k8s.io/release/{programs.KUBERNETES}/bin/linux/amd64", "https://github.com"
programs.FILES += [
    ("eaffef3cd536741b6d55575d729dc5e58613a62079efdc727e92c165e3689099", f"{DL}/kube-controller-manager", {"bin/kube-controller-manager": None}),
    ("16d7e088a0ddf345e9552251d637a2d0b40006a5ad20b37991779adcbaff6fb6", f"{DL}/kube-scheduler", {"bin/kube-scheduler": None}),
    ("f5a4385a2ae1b9dd7f8acae18e002a75c0ebba124ae9d7259aa8dadb50711f46", f"{GITHUB}/kubernetes-sigs/kwok/releases/download/{KWOK}/kwok-linux-amd64", {"bin/kwok": None}),
    ("2f28d95564ec43056c0873f7a25ac7d2a5bba4c8496c72f8b3ee73fd4f54ee24", f"{GITHUB}/kubernetes-sigs/kwok/releases/download/{KWOK}/stage-fast.yaml", {"stages.yaml": None}),
    ("ba0626c66c1edb9f2e0b19ed3bae641c9994c915abb586e3ff226a58bd19034b", f"{GITHUB}/argoproj/argo-cd/releases/download/{ARGO_CD}/argocd-linux-amd64", {"bin/argocd": None}),
    ("d66136c93d0bb5af563e5dc784dfdf1276e13a2e2dbcd559454c84ebebcfbb04", f"https://raw.githubusercontent.com/argoproj/argo-cd/{ARGO_CD}/manifests/install.yaml", {"argo-cd.yaml": None}),
    # Argo CD keeps its cache in Redis: the program from Redis 8.2's image for Debian 12.
    ("d930b02597010f3059f00dded976e066899d06f28702082f8a13754b67881e5d", "image:docker.io/library/redis", {"bin/redis-server": "usr/local/bin/redis-server"}),
]
CONTROL_PLANE = ("bin/kube-controller-manager", "bin/kube-scheduler", "bin/kwok", "stages.yaml")

OUTCOME = "lab.example.com/outcome"
STATE = """      containerStatuses:
      {{ range .spec.containers }}
      - {image: {{ .image | Quote }}, name: {{ .name | Quote }}, imageID: "", ready: %s, started: %s, restartCount: 0, state: %s}
      {{ end }}
"""
RUNNING = '{running: {startedAt: {{ $now | Quote }}}}'


def ended(code, reason):
    return f"{{terminated: {{exitCode: {code}, reason: {reason}, startedAt: {{{{ $now | Quote }}}}, finishedAt: {{{{ $now | Quote }}}}}}}}"


def stage(name, conditions, status, wait=0):
    where = "".join(f"    - {{key: '{key}', operator: {operator}{f', values: [{values}]' if values else ''}}}\n" for key, operator, values in conditions)
    delay = f"  delay: {{durationMilliseconds: {wait}}}\n" if wait else ""
    return (f"apiVersion: kwok.x-k8s.io/v1alpha1\nkind: Stage\nmetadata: {{name: {name}}}\nspec:\n  resourceRef: {{apiGroup: v1, kind: Pod}}\n"
            f"  selector:\n    matchExpressions:\n    - {{key: .metadata.deletionTimestamp, operator: DoesNotExist}}\n{where}{delay}"
            f"  next:\n    statusTemplate: |\n      {{{{ $now := Now }}}}\n{status}")


def starts(ready):
    said = "True" if ready else "False"
    return ("      conditions:\n" + "".join(f'      - {{type: {kind}, status: "{state}", lastTransitionTime: {{{{ $now | Quote }}}}}}\n'
            for kind, state in (("Initialized", "True"), ("PodScheduled", "True"), ("Ready", said), ("ContainersReady", said)))
            + STATE % (str(ready).lower(), "true", RUNNING) + """      {{ with NodeIPsWith .spec.nodeName }}
      hostIP: {{ index . 0 | Quote }}
      {{ end }}
      {{ with PodIPsWith .spec.nodeName ( or .spec.hostNetwork false ) ( or .metadata.uid "" ) ( or .metadata.name "" ) ( or .metadata.namespace "" ) }}
      podIP: {{ index . 0 | Quote }}
      podIPs: [{ip: {{ index . 0 | Quote }}}]
      {{ end }}
      phase: Running
      startTime: {{ $now | Quote }}
""")


def stages(published):
    """KWOK's own stages for the nodes and for a deleted pod, and this file's for what a pod does."""
    kept = [s for s in published.split("\n---\n") if "kind: Node" in s or "name: pod-delete" in s]
    outcome, phase, owner = f'.metadata.annotations["{OUTCOME}"]', ".status.phase", ".metadata.ownerReferences.[].kind"
    return "\n---\n".join([
        *kept,
        stage("pod-runs", [(phase, "In", '"Pending"'), (outcome, "NotIn", '"never-ready"')], starts(True), 1000),
        stage("pod-never-ready", [(phase, "In", '"Pending"'), (outcome, "In", '"never-ready"')], starts(False), 1000),
        stage("pod-finishes", [(phase, "In", '"Running"'), (owner, "In", '"Job"'), (outcome, "NotIn", '"never-ready", "fails"')],
              STATE % ("false", "false", ended(0, "Completed")) + "      phase: Succeeded\n", 500),
        stage("pod-fails", [(phase, "In", '"Running"'), (owner, "In", '"Job"'), (outcome, "In", '"fails"')],
              STATE % ("false", "false", ended(1, "Error")) + "      phase: Failed\n", 500),
    ])


class Nodes(Cluster):
    """`with Nodes("worker-1", "worker-2") as cluster:` a control plane and these nodes, 2 CPUs and 4 GiB each."""
    def __init__(self, *names, more=()):
        super().__init__(*CONTROL_PLANE, *more)
        self.names = names or ("worker-1", "worker-2")

    def begin(self):
        super().begin()
        self.config = str(self.home / "kubeconfig")
        self.start_part("kube-controller-manager")
        self.start_part("kube-scheduler")
        (self.home / "stages.yaml").write_text(stages((self.tools / "stages.yaml").read_text()))
        self.start("kwok", "--kubeconfig", self.config, "--manage-all-nodes=true", "--node-lease-duration-seconds=40", "--config", str(self.home / "stages.yaml"), "--server-address=127.0.0.1:0")
        room = {"cpu": "2", "memory": "4Gi", "pods": "110"}
        self.apply("\n---\n".join(json.dumps({"apiVersion": "v1", "kind": "Node", "metadata": {"name": n, "labels": {"kubernetes.io/hostname": n, "kubernetes.io/os": "linux"}}})
                                  for n in self.names))
        for n in self.names:
            self("PATCH", f"/api/v1/nodes/{n}/status", {"status": {"allocatable": room, "capacity": room}}, "application/merge-patch+json")
        if not until(lambda: all(self.ready_node(n) for n in self.names) and self.default_account(), seconds=60):
            self.running()
            sys.exit("The emulated nodes did not get ready:\n" + self.log("kwok")[-1500:])
        print(f"Emulated nodes (KWOK {KWOK}): {', '.join(self.names)}. The control plane is real; nothing runs inside a pod.")
        return self

    def start_part(self, name):
        """The controller manager or the scheduler. They stop with stop_part, as a broken control plane would have it."""
        more = [f"--service-account-private-key-file={self.home / 'accounts.key'}", f"--root-ca-file={self.home / 'certs/apiserver.crt'}"] if name == "kube-controller-manager" else []
        setattr(self, name, self.start(name, "--kubeconfig", self.config, "--leader-elect=false", "--bind-address=127.0.0.1", "--secure-port=0", *more))

    def stop_part(self, name):
        part = getattr(self, name)
        part.kill()
        part.wait()
        self.programs.remove(part)

    def ready_node(self, name):
        return any(c["type"] == "Ready" and c["status"] == "True" for c in self("GET", f"/api/v1/nodes/{name}")["status"].get("conditions", []))

    def default_account(self):
        try:
            return bool(self("GET", "/api/v1/namespaces/default/serviceaccounts/default"))
        except Refused:
            return False

    def kubectl(self, *args, given=None):
        """What `kubectl ARGS` prints. Refused when it fails."""
        code, out = self.command("kubectl", *args, given=given)
        if code:
            raise Refused(code, out)
        return out

    def json(self, *args):
        return json.loads(self.kubectl("get", *args, "-o", "json"))


class ArgoCD(Nodes):
    """Argo CD's application controller and repository server beside it, and an empty Git repository that they read.

    Not started: its web interface, API server and other controllers. A sync is asked for the way the API server does it, by
    the Application's `operation` field.
    """
    def __init__(self, *names):
        super().__init__(*names, more=("bin/argocd", "bin/redis-server", "argo-cd.yaml"))

    def begin(self):
        super().begin()
        self.kubectl("create", "namespace", "argocd")
        parts = [p for p in (self.tools / "argo-cd.yaml").read_text().split("\n---\n")
                 if any(f"\nkind: {kind}\n" in f"\n{p}" for kind in ("CustomResourceDefinition", "ConfigMap", "Secret"))]
        self.kubectl("-n", "argocd", "apply", "--server-side", "-f", "-", given="\n---\n".join(parts))
        # Asked for by a look at them: `kubectl wait` stops with an error at one that has no conditions yet.
        if not until(self.served, seconds=60):
            sys.exit("The API server doesn't serve Argo CD's kinds.")
        # The Secret is normally filled by Argo CD's API server, which isn't here. The controller wants a key in it.
        self.kubectl("-n", "argocd", "patch", "secret", "argocd-secret", "-p", json.dumps({"stringData": {"server.secretkey": self.token}}))
        self.kubectl("-n", "argocd", "patch", "configmap", "argocd-cm", "-p", json.dumps({"data": {"timeout.reconciliation": "5s", "timeout.reconciliation.jitter": "0s", "cluster.inClusterEnabled": "false"}}))
        # Argo CD runs beside the cluster and not in it, so the cluster is one that it was given.
        self.apply({"apiVersion": "v1", "kind": "Secret", "metadata": {"name": "lab", "namespace": "argocd", "labels": {"argocd.argoproj.io/secret-type": "cluster"}},
                    "stringData": {"name": "lab", "server": self.url, "config": json.dumps({"bearerToken": self.token, "tlsClientConfig": {
                        "caData": base64.b64encode((self.home / "certs/apiserver.crt").read_bytes()).decode()}})}})
        self.apply({"apiVersion": "argoproj.io/v1alpha1", "kind": "AppProject", "metadata": {"name": "default", "namespace": "argocd"},
                    "spec": {"sourceRepos": ["*"], "destinations": [{"namespace": "*", "server": "*"}], "clusterResourceWhitelist": [{"group": "*", "kind": "*"}]}})
        cache, repo, metrics, repo_metrics = (free_port() for _ in range(4))
        self.start("redis-server", "--port", str(cache), "--bind", "127.0.0.1", "--save", "", "--appendonly", "no")
        work = self.home / "argocd"
        for name in ("tls", "ssh", "gpg/source", "gpg/keys", "tmp"):
            (work / name).mkdir(parents=True)
        (work / "ssh/ssh_known_hosts").write_text("")
        (work / "gpg/keys").chmod(0o700)
        env = {"ARGOCD_TLS_DATA_PATH": str(work / "tls"), "ARGOCD_SSH_DATA_PATH": str(work / "ssh"), "ARGOCD_GPG_ENABLED": "false", "ARGOCD_GNUPGHOME": str(work / "gpg/keys"),
               "GNUPGHOME": str(work / "gpg/keys"), "TMPDIR": str(work / "tmp"), "REDIS_PASSWORD": "", "ARGOCD_K8S_CLIENT_QPS": "200", "NO_PROXY": "127.0.0.1,localhost", "no_proxy": "127.0.0.1,localhost"}
        # Argo CD's image has this script, which tells it who signed a commit. Nothing is signed here.
        (self.tools / "bin/git-verify-wrapper.sh").write_text("#!/bin/sh\nexit 0\n")
        (self.tools / "bin/git-verify-wrapper.sh").chmod(0o755)
        for name in ("argocd-repo-server", "argocd-application-controller"):  # one program, which goes by the name it is started with
            (self.tools / "bin" / name).symlink_to("argocd")
        self.start("argocd-repo-server", "--redis", f"127.0.0.1:{cache}", "--address", "127.0.0.1", "--port", str(repo), "--metrics-address", "127.0.0.1", "--metrics-port", str(repo_metrics),
                   "--disable-tls", "--client-ca-path", "", env=env)
        self.start("argocd-application-controller", "--redis", f"127.0.0.1:{cache}", "--repo-server", f"127.0.0.1:{repo}", "--repo-server-plaintext", "--metrics-port", str(metrics),
                   "--kubeconfig", self.config, "--namespace", "argocd", env=env)
        self.repo, self.work = self.home / "git/lab.git", self.home / "git/work"
        self.git("init", "--quiet", "--bare", "--initial-branch=main", str(self.repo), at=self.home)
        self.git("init", "--quiet", "--initial-branch=main", str(self.work), at=self.home)
        print(f"Argo CD {ARGO_CD}: its application controller and repository server, with a Git repository in this folder.")
        return self

    def served(self):
        try:
            return all("items" in self("GET", f"/apis/argoproj.io/v1alpha1/{kind}") for kind in ("applications", "appprojects"))
        except Refused:
            return False

    def git(self, *args, at=None):
        env = {**self.env, "GIT_CONFIG_NOSYSTEM": "1", "GIT_AUTHOR_NAME": "lab", "GIT_AUTHOR_EMAIL": "lab@example.com", "GIT_COMMITTER_NAME": "lab", "GIT_COMMITTER_EMAIL": "lab@example.com"}
        return subprocess.run(["git", *args], cwd=at or self.work, env=env, check=True, capture_output=True, text=True).stdout.strip()

    def commit(self, files, message="a release"):
        """The repository holds exactly these files, {path: text}. Returns the commit."""
        self.git("rm", "-rq", "--ignore-unmatch", ".")
        for name, text in files.items():
            (self.work / name).parent.mkdir(parents=True, exist_ok=True)
            (self.work / name).write_text(text)
        self.git("add", "-A")
        self.git("commit", "--quiet", "--allow-empty", "-m", message)
        self.git("push", "--quiet", str(self.repo), "HEAD:main")
        return self.git("rev-parse", "HEAD")

    def app(self, name, folder, namespace, **policy):
        """An Application for a folder of the repository; `policy` is its syncPolicy."""
        self.apply({"apiVersion": "argoproj.io/v1alpha1", "kind": "Application", "metadata": {"name": name, "namespace": "argocd"}, "spec": {
            "project": "default", "source": {"repoURL": f"file://{self.repo}", "targetRevision": "main", "path": folder},
            "destination": {"server": self.url, "namespace": namespace}, **({"syncPolicy": policy} if policy else {})}})

    def look(self, name):
        return self("GET", f"/apis/argoproj.io/v1alpha1/namespaces/argocd/applications/{name}")

    def sync(self, name, commit, seconds=120, **operation):
        """Asks for a sync of this commit and waits until it has ended. Returns the Application's status then."""
        self("PATCH", f"/apis/argoproj.io/v1alpha1/namespaces/argocd/applications/{name}",
             {"operation": {"initiatedBy": {"username": "lab"}, "sync": {"revision": commit, "syncStrategy": {"hook": {}}, **operation}}}, "application/merge-patch+json")
        return self.ended(name, commit, seconds)

    def ended(self, name, commit, seconds=120):
        begun = time.monotonic()
        while time.monotonic() - begun < seconds:
            self.running()
            app = self.look(name)
            state = app.get("status", {}).get("operationState", {})
            if "operation" not in app and state.get("phase") in ("Succeeded", "Failed", "Error") and state.get("syncResult", {}).get("revision") == commit:
                return app["status"]
            time.sleep(0.3)
        sys.exit(f"The sync did not end in {seconds} seconds: {json.dumps(self.look(name).get('status', {}).get('operationState', {}))[:1500]}\n"
                 + "\n".join(self.log(n)[-1200:] for n in ("argocd-application-controller", "argocd-repo-server")))
