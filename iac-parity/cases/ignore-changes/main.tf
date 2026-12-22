# One resource ignores the change, its twin takes it.
variable "size" {
  type    = number
  default = 2
}

resource "terraform_data" "ignores" {
  input = var.size
  lifecycle {
    ignore_changes = [input]
  }
}

resource "terraform_data" "follows" {
  input = var.size
}
