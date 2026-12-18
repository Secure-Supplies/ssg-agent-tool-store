# telegram_revenue_watch

Owner-only, read-only revenue and health check for the Secure Supplies Telegram bot.

- `migration.sql`: creates `tg_revenue_brief()`; executable by the service role only.
- `analyze.py`: pure findings from the brief (no network, no secrets).
- `PROMPT.md`: the AI prompt for the scheduled watcher.
- Not listed in the public tool manifest on purpose: it reads private business data.

Run it from the owner's own runtime (Jarvis scheduler or a local script) with a server-side credential kept outside this repo.
