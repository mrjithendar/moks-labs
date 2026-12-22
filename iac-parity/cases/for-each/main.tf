# Named copies: the change adds two keys, removes one and edits one.
variable "size" {
  type    = number
  default = 2
}

locals {
  small = { api = 1, web = 1, old = 1 }
  large = { api = 1, web = 2, new = 1, job = 1 }
}

resource "terraform_data" "service" {
  for_each = var.size > 2 ? local.large : local.small
  input    = { name = each.key, copies = each.value }
}
