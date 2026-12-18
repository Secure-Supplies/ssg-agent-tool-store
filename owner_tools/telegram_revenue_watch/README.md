# telegram_revenue_watch

Owner-only, read-only revenue and health check for the Secure Supplies Telegram bot.

- `migration.sql`: creates `tg_revenue_brief()`; executable by the service role only.
- `analyze.py`: pure findings from the brief (no network, no secrets).
- `PROMPT.md`: the AI prompt for the scheduled watcher.
- Not listed in the public tool manifest on purpose: it reads private business data.

Run it from the owner's own runtime (Jarvis scheduler or a local script) with a server-side credential kept outside this repo.

## Runner (`run_watch.py`)
Environment, set by the owner on the Mac (Keychain or shell profile), never in files, logs, chat or git:
- `SUPABASE_PROJECT_REF`: the exact project reference. Only `https://<ref>.supabase.co` is contacted.
- `SUPABASE_SERVICE_ROLE_KEY`: server-side key (see "Next hardening step").

Run: `python3 -m owner_tools.telegram_revenue_watch.run_watch`

Hardening in place: exact host, HTTPS only, redirects refused, response size and shape checked, key never printed, errors reported as "unknown". 23 tests.

## Next hardening step (not done yet)
Replace the service-role key with a dedicated read-only credential that can call only `tg_revenue_brief()`. Until then the key has full database access: keep it on the owner's Mac only.
