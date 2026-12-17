#!/usr/bin/env bash
# Set the WhatsApp production secrets on Fly.io.
#
# Usage (from the repository root):
#
#   ./scripts/fly_set_whatsapp_secrets.sh
#
# It reads the values from backend/.env when present, or from the environment:
#
#   WHATSAPP_VERIFY_TOKEN
#   WHATSAPP_ACCESS_TOKEN
#   WHATSAPP_PHONE_NUMBER_ID
#   WHATSAPP_APP_SECRET
#
# Optional:
#   FLY_APP=zone01-kisumu-api
#   WHATSAPP_API_VERSION=v27.0
#   WHATSAPP_DRY_RUN=false
#   WHATSAPP_REQUIRE_SIGNATURE=true
#
# You must already be logged in (`flyctl auth login`) or have FLY_API_TOKEN set.
# Secret values are never printed by this script.
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
env_file="$root/backend/.env"
fly_app="${FLY_APP:-zone01-kisumu-api}"

if [[ -f "$env_file" ]]; then
  # shellcheck disable=SC1090
  set -a
  . "$env_file"
  set +a
fi

missing=()
for name in WHATSAPP_VERIFY_TOKEN WHATSAPP_ACCESS_TOKEN WHATSAPP_PHONE_NUMBER_ID WHATSAPP_APP_SECRET; do
  value="${!name:-}"
  if [[ -z "$value" ]]; then
    missing+=("$name")
  fi
done
if (( ${#missing[@]} )); then
  echo "Missing required values: ${missing[*]}" >&2
  echo "Add them to $env_file (gitignored) or export them, then run again." >&2
  exit 1
fi

fly_bin="${FLY_BIN:-flyctl}"
if ! command -v "$fly_bin" >/dev/null 2>&1; then
  if [[ -x /tmp/opencode/fly/bin/flyctl ]]; then
    fly_bin="/tmp/opencode/fly/bin/flyctl"
  elif command -v fly >/dev/null 2>&1; then
    fly_bin="fly"
  else
    echo "Fly CLI not found. Install it from https://fly.io/docs/flyctl/install/" >&2
    exit 1
  fi
fi

if ! "$fly_bin" auth whoami >/dev/null 2>&1; then
  echo "Not logged in to Fly. Run: $fly_bin auth login" >&2
  echo "Or set FLY_API_TOKEN before running this script." >&2
  exit 1
fi

echo "Setting WhatsApp secrets for Fly app: $fly_app"
"$fly_bin" secrets set \
  --app "$fly_app" \
  WHATSAPP_VERIFY_TOKEN="$WHATSAPP_VERIFY_TOKEN" \
  WHATSAPP_ACCESS_TOKEN="$WHATSAPP_ACCESS_TOKEN" \
  WHATSAPP_PHONE_NUMBER_ID="$WHATSAPP_PHONE_NUMBER_ID" \
  WHATSAPP_APP_SECRET="$WHATSAPP_APP_SECRET" \
  WHATSAPP_API_VERSION="${WHATSAPP_API_VERSION:-v27.0}" \
  WHATSAPP_DRY_RUN="${WHATSAPP_DRY_RUN:-false}" \
  WHATSAPP_REQUIRE_SIGNATURE="${WHATSAPP_REQUIRE_SIGNATURE:-true}"

echo
echo "Done. Fly rolls the app automatically after setting secrets."
echo "Verify on the deployed machine with:"
echo "  $fly_bin ssh console -a $fly_app -C \"python manage.py whatsapp_check\""
echo
echo "Then make sure Meta uses the same verify token, app secret,"
echo "callback URL (/webhooks/whatsapp/), and subscribes to the messages field."
