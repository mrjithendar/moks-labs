# terraform test, with stand-ins for both providers: no cluster.
mock_provider "helm" {}
mock_provider "kubernetes" {}

variables {
  kube_context = "test"
}

run "plain" {
  command = plan
  assert {
    condition     = length(helm_release.argocd.values) == 1 && length(kubernetes_secret_v1.argocd_redis) == 0
    error_message = "Without Istio and a shared Redis, only values.yaml is used."
  }
}

run "with_istio_and_a_shared_redis" {
  command = plan
  variables {
    istio          = true
    shared_redis   = true
    redis_password = "made-up"
  }
  assert {
    condition = (
      length(helm_release.argocd.values) == 4 &&
      kubernetes_namespace_v1.argocd.metadata[0].labels["istio-injection"] == "enabled" &&
      kubernetes_secret_v1.argocd_redis[0].metadata[0].name == "argocd-redis-valkey"
    )
    error_message = "The sidecar label, the Secret that the chart reads and both extra value files are there."
  }
}

run "a_shared_redis_without_a_password_fails" {
  command = plan
  variables {
    shared_redis = true
  }
  expect_failures = [kubernetes_secret_v1.argocd_redis]
}
