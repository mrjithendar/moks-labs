# GitHub Actions runners on k3s, with Terraform

Code for [Self-Hosted GitHub Actions Runners on k3s with ARC: Every Issue I Hit](https://jithendar.com/blog/github-actions-runners-k3s-arc-terraform).
GitHub's Actions Runner Controller starts one pod per job and deletes it when the job ends. Docker works in every job.

| File | What it holds |
| --- | --- |
| `runners.tf` | Two namespaces, the GitHub App's Secret, a NetworkPolicy (internet only), and the two Helm releases |
| `variables.tf`, `versions.tf` | The settings and the provider versions |
| `values.yaml`, `controller.yaml` | The runner pod with its Docker sidecar, and the controller's log level |
| `image/Dockerfile` | GitHub's runner image plus common tools, each program checked against a SHA-256 |
| `check-image-tag.sh` | Fails until `values.yaml` names the image that the Dockerfile builds |
| `wait-for-listener.sh` | Tells whether GitHub accepted the app |
| `tests/runners.tftest.hcl` | `terraform test` with stand-ins: no cluster and no GitHub |
| `workflow.example.yml` | A first job to try |

## The risk

The Docker sidecar is a **privileged** container, so a job is as good as root on its node: it can read other pods' volumes
and the cluster's credentials. The NetworkPolicy doesn't stop that. Run only workflows that you trust, on a cluster that you
could lose, and never let a public repository's pull requests from forks run here without approval.

## Set it up

1. Create a GitHub App with **Organization > Self-hosted runners: Read and write**, no webhook. Generate a private key and
   install the app.
2. Build the image for your nodes and push it. The script prints its name. Change `example-org` in `values.yaml` to your
   own registry path first. The Dockerfile holds arm64 programs: on amd64, change their names and checksums.

   ```bash
   export RUNNER_IMAGE=ghcr.io/<your organization>/runner
   docker buildx build --platform linux/arm64 -t "$(./check-image-tag.sh)" --push image
   ```

   A private image also needs an `imagePullSecrets` entry in `values.yaml`.
3. Apply:

   ```bash
   export TF_VAR_github_app_id=<app id> TF_VAR_github_app_installation_id=<installation id>
   export TF_VAR_github_app_private_key="$(cat <key file>.pem)"
   terraform init
   terraform apply -var kube_context=<context> -var github_config_url=https://github.com/<your organization>
   ./wait-for-listener.sh k3s
   ```

Terraform keeps the private key in its state, so use a remote backend that is encrypted and that few people can read.

## Upgrade

Helm doesn't upgrade the controller's CRDs. Remove `arc-runners`, then `arc`, delete the `actions.github.com` CRDs, change
`arc_chart_version`, and apply again.

## What differs from the article

`maxRunners`, `minRunners` and the runner's CPU and memory are set here to starting values. The article's cluster set none.
Its Gatekeeper exclusion isn't here: if you run a policy engine that refuses privileged pods, exclude namespace `runners`.
