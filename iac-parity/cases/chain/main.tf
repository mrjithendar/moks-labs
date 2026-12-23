# Two resources, the second built from the first, and an output.
variable "size" {
  type    = number
  default = 2
  validation {
    condition     = var.size > 0
    error_message = "The size must be above zero."
  }
}

resource "terraform_data" "first" {
  input = { name = "made-up", size = var.size }
}

resource "terraform_data" "second" {
  input = "${terraform_data.first.input.name}-${terraform_data.first.input.size}"
}

output "name" {
  value = terraform_data.second.input
}
