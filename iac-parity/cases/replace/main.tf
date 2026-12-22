# A change that forces a new resource, once deleting first and once creating first.
variable "size" {
  type    = number
  default = 2
}

resource "terraform_data" "delete_first" {
  input            = "same"
  triggers_replace = var.size
}

resource "terraform_data" "create_first" {
  input            = "same"
  triggers_replace = [var.size, "fixed"]
  lifecycle {
    create_before_destroy = true
  }
}
