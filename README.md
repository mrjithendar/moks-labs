# MOKS-Labs

Code and raw results behind the measurements in articles on [jithendar.com](https://jithendar.com).
Every lab uses synthetic data and throwaway machines, and says where it ran and what it didn't measure.

A new lab follows [the template](TEMPLATE.md): the method and what would prove it wrong come before the first run, and
every number can be recomputed from the raw files beside it. Until a lab has run, its README says so.

| Lab | What it answers |
| --- | --- |
| [PostgreSQL recovery](postgresql-recovery/) | How long does a restore take on K3s, and which commits are lost? |
| [Bash error handling](bash-error-handling/) | When does a script stop, clean up and report the failure? |
| [Linux disk full](linux-disk-full/) | What do `df`, `du` and `lsof` show about files of known size? |
| [Node.js streams](nodejs-streams/) | How much memory do four ways to compress a file need? |
| [Secrets in Terraform state](terraform-state-secrets/) | Where does a sensitive value end up? |
| [Shell scripting vs Python](shell-vs-python/) | Do the article's examples print what it says? |
| [Terraform lifecycle rules](terraform-lifecycle-rules/) | What do three lifecycle rules change in plan, apply and state? |
| [Failed migration](postgresql-failed-migration/) | What does a migration file leave behind when it fails halfway? |
| [Multi-arch checks](multi-arch-binary-checks/) | Do the checks that need no container tell amd64 and arm64 apart? |
| [INP budget gate](inp-budget-gate/) | When does the article's budget script fail a build? |
| [EKS upgrade steps](eks-upgrade-steps/) | What does each upgrade and rollback command do, on AWS's own emulator? |
| [VPC Lattice canary](vpc-lattice-canary/) | Where do a header rule, a weight of 0 and a refused update send requests, on AWS's own emulator? |
| [AI on two shared vCPUs](cpu-ai-inference/) | How fast are bge-m3 and four small language models without a GPU? |
| [cert-manager renewal](cert-manager-renewal/) | When is a certificate renewed, with which key, and how long does cert-manager wait after a failure? |
| [Gateway API with Istio](gateway-api-istio/) | What does Istio make of a Gateway and its routes, and which requests get through? |
| [Argo CD sync waves](argocd-sync-waves/) | In which order does a sync run, and what is live after each step that fails? |

## Code from the articles

[`examples/`](examples/) holds copy-ready versions of the code that some articles describe. They are examples and not labs:
nothing there runs on the lab desktop, and no number there is a measurement.

## Tests that run by themselves

A folder with a `lab.json` is a test that the lab desktop can run without anyone typing. The file names the article, the
tools it needs, how long it may take and the exact commands. The desktop runs only what is on `main`, as a user with no
access to anything else, and hands the output to the article's page.

A new or changed test comes as a pull request. `checks/safety.py` looks for keys, addresses, administrator commands,
installs and downloads. Every test of ten minutes or less also runs on a throwaway GitHub machine, if that has the tools.
Merging is the approval to run it on the desktop, so read the test first.

A test of a Kubernetes controller needs neither a cluster nor an install. Its `programs.py` downloads an API server, its store
and the controllers as single programs, each against a fixed SHA-256, and its `cluster.py` starts them on 127.0.0.1. All of it
is in a temporary folder that is removed when the test ends. There is no node, so no container runs. This is the only download
that `checks/safety.py` allows: the file must be the same as [checks/programs.py](checks/programs.py).

### Tests on an emulated Kubernetes

A test that needs nodes and pods adds [checks/nodes.py](checks/nodes.py): the real controller manager and scheduler, and
[KWOK](https://kwok.sigs.k8s.io/), which plays the nodes. The scheduler places pods, controllers replace them, rollouts and
drains go their way, and with its second class Argo CD syncs from a Git repository in the same folder. **Nothing runs inside
a pod.** An emulated pod gets ready, never gets ready or fails, as the test's `lab.example.com/outcome` annotation says. So such a
test can't show a crash, a memory limit, DNS, a network policy or anything else that a kubelet, a network or a container
does, and its title says that it ran on an emulated Kubernetes.

The tests in `articles/` are different. Each one is written for a new article and merged once every check has passed, so it
runs in a closed box ([checks/box.py](checks/box.py)), here and on the desktop: no network, no sockets, no files but its own.
Its pull request may change nothing but its own folder. `bash checks/trial.sh FOLDER` runs one the same way.

The tests in `emulated/` are written for new articles too. The box lets no program reach the cluster, not even on 127.0.0.1, so
they hold no program: only manifests and `steps.json`, a list of `kubectl` commands with what the article says about each.
[checks/steps.py](checks/steps.py) runs them on the emulated Kubernetes and refuses every other command, flag, file and
address, and every object that would make the API server call out.

Licensed under the [MIT License](LICENSE).
