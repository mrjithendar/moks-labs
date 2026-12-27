terraform {
  required_version = ">= 1.5"

  required_providers {
    vastai = {
      source  = "berops/vastai"
      version = "0.1.1"
    }
  }
}

# Reads VASTAI_API_KEY from the environment.
provider "vastai" {}

variable "vm_template_hash_id" {
  description = "Hash ID of the Vast.ai Ubuntu 22.04 VM template. Add your public SSH key to Vast.ai before applying."
  type        = string
  nullable    = false

  validation {
    condition     = can(regex("^[[:xdigit:]]{32}$", var.vm_template_hash_id))
    error_message = "Use the 32-character template hash, not the template name or creator ID."
  }
}

variable "max_usd_per_hour" {
  description = "Maximum quoted on-demand rental price including the selected disk. Bandwidth and tax are separate."
  type        = number
  default     = 0.23

  validation {
    condition     = var.max_usd_per_hour > 0
    error_message = "Set a positive hourly price ceiling."
  }
}

locals {
  disk_gb = 80
}

resource "vastai_instance" "ollama" {
  label            = "moks-ollama-rtx3090"
  vm               = true
  template_hash_id = var.vm_template_hash_id
  runtype          = "ssh"
  disk             = local.disk_gb
  cancel_unavail   = true

  search_offer {
    type                = "ondemand"
    gpu_name            = { eq = "RTX 3090" }
    num_gpus            = { eq = 1 }
    vms_enabled         = { eq = true }
    verified            = { eq = true }
    reliability         = { gte = 0.99 }
    cpu_cores_effective = { gte = 4 }
    cpu_ram             = { gte = 16384 }
    disk_space          = { gte = local.disk_gb }
    allocated_storage   = local.disk_gb
    dph_total           = { lte = var.max_usd_per_hour }
    order               = [["dph_total", "asc"]]
  }

  # Ollama is reachable on the VM loopback interface over SSH forwarding.
  onstart = <<-BASH
    #!/usr/bin/env bash
    set -euo pipefail
    exec > >(tee -a /var/log/moks-ollama-bootstrap.log) 2>&1

    for attempt in $(seq 1 30); do
      if nvidia-smi -L; then
        break
      fi
      sleep 5
    done
    nvidia-smi -L

    if ! command -v ollama >/dev/null; then
      installer=$(mktemp)
      trap 'rm -f "$installer"' EXIT
      curl -fsSL https://ollama.com/install.sh -o "$installer"
      sh "$installer"
    fi

    install -d /etc/systemd/system/ollama.service.d
    cat > /etc/systemd/system/ollama.service.d/moks.conf <<'SYSTEMD'
    [Service]
    Environment="OLLAMA_HOST=127.0.0.1:11434"
    Environment="OLLAMA_CONTEXT_LENGTH=32768"
    Environment="OLLAMA_NUM_PARALLEL=1"
    SYSTEMD

    systemctl daemon-reload
    systemctl enable ollama
    systemctl restart ollama
    for attempt in $(seq 1 30); do
      if curl -fsS http://127.0.0.1:11434/api/version >/dev/null; then
        break
      fi
      sleep 2
    done
    curl -fsS http://127.0.0.1:11434/api/version >/dev/null
    OLLAMA_HOST=http://127.0.0.1:11434 ollama pull qwen3-coder:30b
  BASH

  timeouts {
    create = "45m"
  }
}

output "instance" {
  value = {
    id           = vastai_instance.ollama.id
    gpu          = vastai_instance.ollama.gpu_name
    location     = vastai_instance.ollama.geolocation
    usd_per_hour = vastai_instance.ollama.dph_total
    ssh_host     = vastai_instance.ollama.ssh_host
    ssh_port     = vastai_instance.ollama.ssh_port
  }
}
