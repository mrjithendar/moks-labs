# terraform test, with stand-ins for both providers: no cluster and no GitHub.
mock_provider "helm" {}
mock_provider "kubernetes" {}

variables {
  kube_context               = "test"
  github_config_url          = "https://github.com/example-org"
  github_app_id              = "1"
  github_app_installation_id = "2"
  github_app_private_key     = "not-a-real-key"
}

run "one_version_and_two_namespaces" {
  command = plan
  assert {
    condition = (
      helm_release.arc_runners.version == helm_release.arc_controller.version &&
      helm_release.arc_controller.namespace == "runners-system" &&
      helm_release.arc_runners.namespace == "runners" &&
      kubernetes_network_policy_v1.runners.metadata[0].namespace == helm_release.arc_runners.namespace
    )
    error_message = "Both charts are on one version, and the runners have their own namespace with a NetworkPolicy."
  }
}

run "without_the_app_fails" {
  command = plan
  variables {
    github_app_private_key = ""
  }
  expect_failures = [kubernetes_secret_v1.runners_github_app]
}

run "a_bad_address_fails" {
  command = plan
  variables {
    github_config_url = "github.com/example-org"
  }
  expect_failures = [var.github_config_url]
}
