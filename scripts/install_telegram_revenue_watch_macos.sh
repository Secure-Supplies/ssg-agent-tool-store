#!/bin/bash
set -Eeuo pipefail

ROOT="$HOME/Documents/SSG agents"
STORE="$ROOT/ssg-agent-tool-store"
JARVIS="$ROOT/SECURE-SUPPLIES-JARVIS"
SERVICE="SecureSuppliesTelegramRevenueWatch"

fail() { printf '\nSTOP: %s\n' "$1" >&2; exit 1; }
command -v git >/dev/null 2>&1 || fail "Git is not installed."
command -v python3 >/dev/null 2>&1 || fail "Python 3 is not installed."
command -v security >/dev/null 2>&1 || fail "macOS Keychain utility is unavailable."

mkdir -p "$ROOT"
if [ ! -d "$STORE/.git" ]; then
  git clone https://github.com/Secure-Supplies/ssg-agent-tool-store.git "$STORE" || fail "Could not clone the agent tool store."
else
  git -C "$STORE" status --porcelain | grep -q . && fail "Tool-store checkout has local changes; stopping without overwriting them."
  git -C "$STORE" fetch origin main || fail "Could not fetch tool-store main."
  git -C "$STORE" checkout main >/dev/null 2>&1 || fail "Could not select tool-store main."
  git -C "$STORE" pull --ff-only origin main || fail "Tool-store main is not a safe fast-forward."
fi

if [ ! -d "$JARVIS/.git" ]; then
  git clone https://github.com/SecureSupplies/SECURE-SUPPLIES-JARVIS.git "$JARVIS" || fail "Could not clone the JARVIS repository."
else
  git -C "$JARVIS" status --porcelain | grep -q . && fail "JARVIS checkout has local changes; stopping without overwriting them."
  git -C "$JARVIS" fetch origin main || fail "Could not fetch JARVIS main."
  git -C "$JARVIS" checkout main >/dev/null 2>&1 || fail "Could not select JARVIS main."
  git -C "$JARVIS" pull --ff-only origin main || fail "JARVIS main is not a safe fast-forward."
fi

cd "$STORE"
python3 -m pytest -q tests || fail "Tests failed. No live Supabase request was made."

PROMPT="$JARVIS/prompts/JARVIS_TELEGRAM_MONITOR_SYSTEM_PROMPT_V1_20261218.md"
[ -s "$PROMPT" ] || fail "JARVIS monitoring prompt is missing."
mkdir -p "$JARVIS/local_prompts"
cp "$PROMPT" "$JARVIS/local_prompts/JARVIS_TELEGRAM_MONITOR_SYSTEM_PROMPT_V1_20261218.md"

printf '\nEnter the Supabase project reference (the part before .supabase.co).\n'
read -r -p "Project reference: " PROJECT_REF
[[ "$PROJECT_REF" =~ ^[a-z0-9]{20}$ ]] || fail "Project reference format is invalid."
SUPABASE_URL="https://${PROJECT_REF}.supabase.co"

printf '\nThe next prompt is hidden. Enter the Supabase service-role key.\n'
printf 'WARNING: service_role is privileged, not a read-only key.\n'
read -r -s -p "Service-role key: " KEY
printf '\n'
[ -n "$KEY" ] || fail "No key supplied."
printf '%s' "$KEY" | grep -q $'\n' && fail "Key contains a newline."

# Keychain prompts for the password; the secret is not placed in shell history or argv.
security add-generic-password -U -s "$SERVICE" -a "$PROJECT_REF" -w || fail "Could not store the credential in macOS Keychain."
printf '%s' "$KEY" | security add-generic-password -U -s "${SERVICE}-pending" -a "$PROJECT_REF" -w >/dev/null 2>&1 && security delete-generic-password -s "${SERVICE}-pending" -a "$PROJECT_REF" >/dev/null 2>&1 || true
unset KEY

# Retrieve the existing Keychain item without printing it.
SUPABASE_SERVICE_ROLE_KEY="$(security find-generic-password -w -s "$SERVICE" -a "$PROJECT_REF" 2>/dev/null)" || fail "Could not retrieve the Keychain credential."
[ -n "$SUPABASE_SERVICE_ROLE_KEY" ] || fail "Keychain item is empty."
export SUPABASE_URL SUPABASE_SERVICE_ROLE_KEY
printf '\nRunning one read-only revenue brief request. No Telegram messages or writes will be made.\n'
python3 -m owner_tools.telegram_revenue_watch.run_watch || fail "Revenue watch failed. See the safe error above."
unset SUPABASE_SERVICE_ROLE_KEY

printf '\nINSTALL COMPLETE: tests passed, prompt copied, one report completed.\n'
printf 'Keychain service: %s (account is the Supabase project reference).\n' "$SERVICE"
printf 'No database migration was applied. If tg_revenue_brief() is missing, the report will fail safely.\n'
