# GitHub Actions runners on your own cluster, with GitHub's Actions Runner Controller (ARC) and one runner scale set.
#   runners-system  release arc: the controller, and the listener that asks GitHub for queued jobs
#   runners         release arc-runners: one pod per job, deleted when the job ends
# Two namespaces, as GitHub recommends: the controller's ServiceAccount can manage pods, Secrets and RBAC wherever a
# scale set lives, so it never shares a namespace with the code that a job runs.

locals {
  # Controller and scale set charts must be on the same version. Helm never upgrades the controller's CRDs: a new
  # version is an uninstall and reinstall (README.md, "Upgrade").
  arc_chart_version     = "0.15.1"
  arc_chart_repository  = "oci://ghcr.io/actions/actions-runner-controller-charts"
  runners_controller_sa = "arc-gha-rs-controller" # chart gha-runner-scale-set-controller: <release>-gha-rs-controller
}

# Pod Security: baseline for the controller, privileged for the runners, whose Docker daemon (the dind sidecar) is a
# privileged container (README.md, "The risk").
resource "kubernetes_namespace_v1" "runners_system" {
  metadata {
    name = "runners-system"
    labels = {
      "app.kubernetes.io/part-of"          = "github-runners"
      "pod-security.kubernetes.io/enforce" = "baseline"
    }
  }
}

resource "kubernetes_namespace_v1" "runners" {
  metadata {
    name = "runners"
    labels = {
      "app.kubernetes.io/part-of"          = "github-runners"
      "pod-security.kubernetes.io/enforce" = "privileged"
    }
  }
}

# The scale set's githubConfigSecret. Runner pods run as the chart's own ServiceAccount without
# permissions, which cannot read it.
resource "kubernetes_secret_v1" "runners_github_app" {
  metadata {
    name      = "github-app"
    namespace = kubernetes_namespace_v1.runners.metadata[0].name
    labels = {
      "app.kubernetes.io/part-of"    = "github-runners"
      "app.kubernetes.io/managed-by" = "terraform"
    }
  }
  data = {
    github_app_id              = var.github_app_id
    github_app_installation_id = var.github_app_installation_id
    github_app_private_key     = var.github_app_private_key
  }

  lifecycle {
    precondition {
      condition     = var.github_app_id != "" && var.github_app_installation_id != "" && nonsensitive(var.github_app_private_key != "")
      error_message = "The GitHub App is not configured: export TF_VAR_github_app_id, TF_VAR_github_app_installation_id and TF_VAR_github_app_private_key (README.md)."
    }
  }
}

# Jobs run whatever their workflow (and every action and package it pulls) says, so runner pods get the internet and
# nothing else: DNS through CoreDNS, then public addresses only, any port (git, apt over http, registries...). No pod,
# Service or node in private ranges, and not the cloud's metadata service (169.254.169.254). Nothing may connect to them.
# Nodes with public addresses stay reachable: add yours to `except`. Your CNI must enforce NetworkPolicy; k3s does.
resource "kubernetes_network_policy_v1" "runners" {
  metadata {
    name      = "runners"
    namespace = kubernetes_namespace_v1.runners.metadata[0].name
    labels = {
      "app.kubernetes.io/part-of" = "github-runners"
    }
  }
  spec {
    pod_selector {}
    policy_types = ["Ingress", "Egress"]

    egress {
      to {
        namespace_selector {
          match_labels = { "kubernetes.io/metadata.name" = "kube-system" }
        }
        pod_selector {
          match_labels = { "k8s-app" = "kube-dns" }
        }
      }
      ports {
        port     = "53"
        protocol = "UDP"
      }
      ports {
        port     = "53"
        protocol = "TCP"
      }
    }

    egress {
      to {
        ip_block {
          cidr   = "0.0.0.0/0"
          except = ["10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "100.64.0.0/10", "169.254.0.0/16"]
        }
      }
    }
  }
}

resource "helm_release" "arc_controller" {
  name       = "arc"
  namespace  = kubernetes_namespace_v1.runners_system.metadata[0].name
  repository = local.arc_chart_repository
  chart      = "gha-runner-scale-set-controller"
  version    = local.arc_chart_version
  values     = [file("${path.module}/controller.yaml")]

  wait    = true
  timeout = var.helm_timeout
}

# Helm waits for nothing here (the chart renders an AutoscalingRunnerSet, not pods): wait-for-listener.sh checks the
# listener pod afterwards, which only starts once GitHub has accepted the app's credentials.
resource "helm_release" "arc_runners" {
  name       = "arc-runners"
  namespace  = kubernetes_namespace_v1.runners.metadata[0].name
  repository = local.arc_chart_repository
  chart      = "gha-runner-scale-set"
  version    = local.arc_chart_version
  values = [
    file("${path.module}/values.yaml"),
    yamlencode({
      githubConfigUrl    = var.github_config_url
      githubConfigSecret = kubernetes_secret_v1.runners_github_app.metadata[0].name
      runnerScaleSetName = var.scale_set_name
      # Named, so the chart does not search the cluster for the controller while rendering.
      controllerServiceAccount = {
        namespace = helm_release.arc_controller.namespace
        name      = local.runners_controller_sa
      }
    }),
  ]

  wait    = true
  timeout = var.helm_timeout

  # The AutoscalingRunnerSet CRD comes with the controller, and no runner pod starts before its NetworkPolicy.
  depends_on = [helm_release.arc_controller, kubernetes_network_policy_v1.runners]
}
