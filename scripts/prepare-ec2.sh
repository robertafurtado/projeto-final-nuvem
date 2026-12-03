#!/usr/bin/env bash
# Opcional: copie como user data no lancamento de Ubuntu Server LTS.
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y docker.io curl
systemctl enable --now docker
usermod -aG docker ubuntu
