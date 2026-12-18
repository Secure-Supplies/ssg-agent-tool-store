#!/bin/bash
set -Eeuo pipefail

ROOT="$HOME/Documents/SSG agents"
STORE="$ROOT/ssg-agent-tool-store"
JARVIS="$ROOT/SECURE-SUPPLIES-JARVIS"
PROJECT_REF="zezunlbiyxstyyvzfecu"
KEYCHAIN_SERVICE="tg-brief-key"
KEYCHAIN_ACCOUNT="$USER"

fail() { printf '\nSTOP: %s\n' "$1" >&2; exit 1; }
command -v git >/dev/null 2>&1 || fail "Git is not installed."
command -v python3 >/dev/null 2>&1 || fail "Python 3 is not installed."
command -v security >/dev/null 2>&1 || fail "macOS Keychain utility is unavailable."

mkdir -p "$ROOT"
if [ ! -d "$STORE/.git" ]; then
  git clone https://github.com/Secure-Supplies/ssg-agent-tool-store.git "$STORE" || fail "Could not clone the tool store."
else
  [ -z "$(git -C "$STORE" status --porcelain)" ] || fail "Tool-store checkout has local changes; stopping without overwriting them."
  git -C "$STORE" fetch origin main || fail "Could not fetch tool-store main."
  git -C "$STORE" checkout main >/dev/null 2>&1 || fail "Could not select tool-store main."
  git -C "$STORE" pull --ff-only origin main || fail "Tool-store main is not a safe fast-forward."
fi

if [ ! -d "$JARVIS/.git" ]; then
  git clone https://github.com/SecureSupplies/SECURE-SUPPLIES-JARVIS.git "$JARVIS" || fail "Could not clone JARVIS."
else
  [ -z "$(git -C "$JARVIS" status --porcelain)" ] || fail "JARVIS checkout has local changes; stopping without overwriting them."
  git -C "$JARVIS" fetch origin main || fail "Could not fetch JARVIS main."
  git -C "$JARVIS" checkout main >/dev/null 2>&1 || fail "Could not select JARVIS main."
  git -C "$JARVIS" pull --ff-only origin main || fail "JARVIS main is not a safe fast-forward."
fi

VENV="$ROOT/.venv-telegram-watch"
python3 -m venv "$VENV" || fail "Could not create isolated Python environment."
"$VENV/bin/python" -m pip install --disable-pip-version-check pytest || fail "Could not install pytest."
cd "$STORE"
"$VENV/bin/python" -m pytest -q tests/test_telegram_revenue_watch.py tests/test_telegram_revenue_watch_transport.py || fail "Telegram Revenue Watch tests failed; no live request was made."

PROMPT="$JARVIS/prompts/JARVIS_TELEGRAM_MONITOR_SYSTEM_PROMPT_V1_20261218.md"
[ -s "$PROMPT" ] || fail "JARVIS monitoring prompt is missing."
mkdir -p "$JARVIS/local_prompts"
cp "$PROMPT" "$JARVIS/local_prompts/JARVIS_TELEGRAM_MONITOR_SYSTEM_PROMPT_V1_20261218.md"

TG_BRIEF_KEY="$(security find-generic-password -a "$KEYCHAIN_ACCOUNT" -s "$KEYCHAIN_SERVICE" -w 2>/dev/null)" || fail "Dedicated brief key not found in Keychain."
[ "${#TG_BRIEF_KEY}" -ge 32 ] || fail "Keychain brief key is missing or too short."
export TG_BRIEF_KEY
export SUPABASE_PROJECT_REF="$PROJECT_REF"

printf '\nRunning one authenticated read-only revenue brief request.\n'
"$VENV/bin/python" -m owner_tools.telegram_revenue_watch.run_watch || fail "Revenue brief request failed. No Telegram writes were made."
unset TG_BRIEF_KEY

printf '\nINSTALL COMPLETE: focused tests passed, prompt copied, one read-only brief completed.\n'
printf 'Credential source: macOS Keychain service %s; account %s.\n' "$KEYCHAIN_SERVICE" "$KEYCHAIN_ACCOUNT"
printf 'No service-role key is requested, read, or exported by this installer.\n'
