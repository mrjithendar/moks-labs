# Argo CD on k3s with Terraform and Helm

Code for [How I Installed Argo CD on k3s with Terraform and Helm: Every Value Explained](https://jithendar.com/blog/argocd-k3s-hetzner-terraform-helm).
It installs the official chart under `/argocd`, and shows how the first applications come from Git.

| File | What it holds |
| --- | --- |
| `argocd.tf`, `variables.tf`, `versions.tf` | The namespace, the Helm release, and two switches |
| `values.yaml` | The chart's values: sub-path, resources, and the parts that are switched off |
| `values-istio.yaml` | With `istio = true`: the route for `/argocd`, safe behind a cache |
| `values-shared-redis.yaml` | With `shared_redis = true`: a Valkey or Redis that is already there |
| `root-virtualservice.example.yaml` | The host's routing table that hands `/argocd` over |
| `gitops/` | Two projects, an app of apps, and one small application |
| `tests/argocd.tftest.hcl` | `terraform test` with stand-ins, no cluster |

## Install it

Change `example.com` in `values.yaml` first.

```bash
terraform init
terraform apply -var kube_context=<context>

# The first admin password. Change it after you sign in, then delete this Secret.
kubectl -n argocd get secret argocd-initial-admin-secret -o jsonpath='{.data.password}' | base64 --decode; echo
kubectl -n argocd port-forward svc/argocd-server 8080:80   # then open http://localhost:8080/argocd
```

Argo CD speaks plain HTTP here (`server.insecure`), so something in front must end TLS before anyone else reaches it.

## Add the applications

Put `gitops/` into a repository of your own, change `example-org/gitops` in its files, then:

```bash
kubectl apply -f gitops/project.yaml -f gitops/root.yaml
```

A private repository also needs its credentials in Argo CD.

## What differs from the article

- The article's cluster has Istio and a shared Valkey. Both are switches here and off by default, so this also installs on a
  plain k3s cluster.
- The server itself, the load balancer and the certificate aren't here.
- The files in `gitops/` are a small made-up example of the same layout.
