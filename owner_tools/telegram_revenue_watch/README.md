# telegram_revenue_watch

Owner-only, read-only revenue and health check for the Secure Supplies Telegram bot.

- `migration.sql`: creates `tg_revenue_brief()`; executable by the service role only.
- `analyze.py`: pure findings from the brief (no network, no secrets).
- `PROMPT.md`: the AI prompt for the scheduled watcher.
- Not listed in the public tool manifest on purpose: it reads private business data.

Run it from the owner's own runtime (Jarvis scheduler or a local script) with a server-side credential kept outside this repo.

## Runner (`run_watch.py`) and the read-only brief key
The runner calls the `tg-brief` function with its own read-only key. That key can return counts and nothing else; the service-role key is not used on the Mac.

Environment on the Mac (Keychain or shell profile; never in files, logs, chat or git):
- `SUPABASE_PROJECT_REF`: the exact project reference. Only `https://<ref>.supabase.co` is contacted.
- `TG_BRIEF_KEY`: your own random key, 32+ characters.

### One-time setup (owner)
```bash
KEY=$(openssl rand -hex 32)
security add-generic-password -a "$USER" -s tg-brief-key -w "$KEY"
echo -n "$KEY" | shasum -a 256 | cut -d' ' -f1   # send ONLY this 64-character hash to Claude
unset KEY
```
The hash is stored in the database as `brief_key_sha256`; the key itself never leaves your Mac. Until the hash is set, every call is refused.

### Run
```bash
export SUPABASE_PROJECT_REF=<project ref>
export TG_BRIEF_KEY=$(security find-generic-password -s tg-brief-key -w)
python3 -m owner_tools.telegram_revenue_watch.run_watch
```
Hardening: exact host, HTTPS only, redirects refused, response size and shape checked, key never printed, errors reported as "unknown". 23 tests. To rotate: repeat setup and send the new hash.
