# The number of copies grows from 2 to 4, and a rollback has to delete the last two.
variable "size" {
  type    = number
  default = 2
}

resource "terraform_data" "copy" {
  count = var.size
  input = "copy-${count.index}"
}

output "names" {
  value = terraform_data.copy[*].input
}
