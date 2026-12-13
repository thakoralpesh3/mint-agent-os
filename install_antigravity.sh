#!/usr/bin/env bash
set -euo pipefail

if [[ "${EUID}" -ne 0 ]]; then
  echo "Run this installer as root (for example: sudo $0)." >&2
  exit 1
fi

if [[ "$(dpkg --print-architecture)" != "amd64" ]]; then
  echo "The official Antigravity apt package is available for amd64 only." >&2
  exit 1
fi

keyring=/etc/apt/keyrings/antigravity-repo-key.gpg
source_file=/etc/apt/sources.list.d/antigravity.list
key_tmp=$(mktemp)
source_tmp=$(mktemp)
trap 'rm -f "$key_tmp" "$source_tmp"' EXIT

apt-get update
DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends ca-certificates curl gnupg
curl --fail --location --silent --show-error --retry 3 --connect-timeout 15 --max-time 120 \
  https://us-central1-apt.pkg.dev/doc/repo-signing-key.gpg |
  gpg --dearmor --yes --output "$key_tmp"
install -d -m 0755 /etc/apt/keyrings /etc/apt/sources.list.d
install -m 0644 "$key_tmp" "$keyring"
printf '%s\n' \
  'deb [arch=amd64 signed-by=/etc/apt/keyrings/antigravity-repo-key.gpg] https://us-central1-apt.pkg.dev/projects/antigravity-auto-updater-dev/ antigravity-debian main' \
  > "$source_tmp"
install -m 0644 "$source_tmp" "$source_file"

apt-get update
DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends antigravity
