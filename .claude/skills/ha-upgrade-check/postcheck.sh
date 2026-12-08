#!/usr/bin/env bash
# Read-only HA health snapshot on epicurus (token stays on the host).
# Usage: postcheck.sh [outfile]   — diff two runs to see what an upgrade step changed.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
out="${1:-/dev/stdout}"
ssh epicurus 'docker exec -i -e HA_TOKEN="$(cat /root/homeassistant/.deploy_token)" homeassistant python3 -' \
  < "$here/postcheck.py" > "$out"
