variable "kubeconfig_path" {
  description = "Your kubeconfig file."
  type        = string
  default     = "~/.kube/config"
}

variable "kube_context" {
  description = "The context of the cluster to install into. No default, so that nothing lands in the wrong cluster."
  type        = string
}

variable "istio" {
  description = "Put Argo CD in the mesh and route /argocd to it (values-istio.yaml). Needs Istio in the cluster."
  type        = bool
  default     = false
}

variable "shared_redis" {
  description = "Use a Valkey or Redis that is already there (values-shared-redis.yaml). Otherwise the chart runs its own."
  type        = bool
  default     = false
}

variable "redis_password" {
  description = "Password of the user argocd on the shared server: long and random. Export it as TF_VAR_redis_password."
  type        = string
  default     = ""
  sensitive   = true
}

variable "helm_timeout" {
  description = "Seconds that Helm waits for a release."
  type        = number
  default     = 600
}
