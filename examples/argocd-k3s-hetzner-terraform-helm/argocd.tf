# Argo CD at /argocd, from the official chart.

locals {
  shared_redis = yamldecode(file("${path.module}/values-shared-redis.yaml"))
}

# In the mesh when a shared server accepts only mTLS: then every Argo CD pod needs a sidecar.
resource "kubernetes_namespace_v1" "argocd" {
  metadata {
    name = "argocd"
    labels = merge(
      { "app.kubernetes.io/part-of" = "argocd" },
      var.istio ? { "istio-injection" = "enabled" } : {},
    )
  }
}

# What the chart's externalRedis.existingSecret reads. The chart fixes the two key names. The shared server must not be an
# Argo CD Application itself, or the GitOps controller would depend on something that it deploys.
resource "kubernetes_secret_v1" "argocd_redis" {
  count = var.shared_redis ? 1 : 0
  metadata {
    name      = local.shared_redis.externalRedis.existingSecret
    namespace = kubernetes_namespace_v1.argocd.metadata[0].name
    labels = {
      "app.kubernetes.io/part-of"    = "argocd"
      "app.kubernetes.io/managed-by" = "terraform"
    }
  }
  data = {
    redis-username = "argocd"
    redis-password = var.redis_password
  }

  lifecycle {
    precondition {
      condition     = nonsensitive(var.redis_password != "")
      error_message = "shared_redis = true needs a password: export TF_VAR_redis_password."
    }
  }
}

resource "helm_release" "argocd" {
  name       = "argocd"
  namespace  = kubernetes_namespace_v1.argocd.metadata[0].name
  repository = "https://argoproj.github.io/argo-helm"
  chart      = "argo-cd"
  version    = "10.10.5"
  values = concat(
    [file("${path.module}/values.yaml")],
    var.istio ? [file("${path.module}/values-istio.yaml")] : [],
    var.shared_redis ? [
      file("${path.module}/values-shared-redis.yaml"),
      # The pods read the password at start, so a new one must restart them.
      yamlencode({ global = { podAnnotations = { "checksum/redis" = nonsensitive(sha256(var.redis_password)) } } }),
    ] : [],
  )

  wait    = true
  timeout = var.helm_timeout

  depends_on = [kubernetes_secret_v1.argocd_redis]
}
