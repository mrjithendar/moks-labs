variable "kubeconfig_path" {
  description = "Your kubeconfig file."
  type        = string
  default     = "~/.kube/config"
}

variable "kube_context" {
  description = "The context of the cluster to install into. No default, so that nothing lands in the wrong cluster."
  type        = string
}

variable "scale_set_name" {
  description = "The name of the runner scale set, which is also what a workflow writes in runs-on."
  type        = string
  default     = "k3s"
}

variable "github_config_url" {
  description = "Where the runners register: https://github.com/<organization>, or https://github.com/<owner>/<repository>."
  type        = string
  validation {
    condition     = can(regex("^https://github\\.com/[A-Za-z0-9-]+(/[A-Za-z0-9._-]+)?$", var.github_config_url))
    error_message = "github_config_url is https://github.com/<organization> or https://github.com/<owner>/<repository>."
  }
}

# The GitHub App that the controller signs in as. Export these as TF_VAR_..., never write them into a tfvars file.
variable "github_app_id" {
  type    = string
  default = ""
}

variable "github_app_installation_id" {
  type    = string
  default = ""
}

variable "github_app_private_key" {
  type      = string
  default   = ""
  sensitive = true
}

variable "helm_timeout" {
  description = "Seconds that Helm waits for a release."
  type        = number
  default     = 600
}
