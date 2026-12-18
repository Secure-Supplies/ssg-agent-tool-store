# Telegram Revenue Watch — Mac installation and security notes

## What it does
Runs one bounded HTTPS request to the configured Supabase project's `tg_revenue_brief()` RPC, analyses the returned JSON locally, and prints a short operational report. It does not use Telegram APIs, call `getUpdates`, send messages, publish posts, change products, alter orders, refund, pay, or change settings.

## Credential warning
The current SQL migration grants execution to `service_role`. A Supabase service-role key is a privileged credential and is NOT read-only, even though this client only invokes a read-oriented function. Store it only in macOS Keychain; never paste it into chat, commit it, put it in a report, or echo it. The runtime retrieves it into process memory for the HTTPS request. A dedicated least-privilege database role/JWT should replace service_role before unattended production use.

## Transport safeguards
The runner accepts only an exact HTTPS Supabase project host, rejects userinfo, nonstandard ports, paths, query strings and fragments, refuses redirects, enforces a 15-second timeout and 1 MB response cap, and does not print exception text that might contain request details. The configured host is derived from the project reference rather than accepted as an arbitrary URL.

## Database prerequisite
The migration `owner_tools/telegram_revenue_watch/migration.sql` must already have been reviewed and applied by the owner in the intended Supabase project. The installer does not apply migrations or modify database permissions. If the RPC is missing, the runner stops and reports that the data is unknown.

## Mac installation
Run the installer from a Terminal prompt after reviewing it:
`bash scripts/install_telegram_revenue_watch_macos.sh`

It clones or fast-forwards clean checkouts under `~/Documents/SSG agents`, runs the tests, copies the monitoring prompt into the JARVIS local prompt folder, stores the credential using macOS Keychain, and executes one report. It refuses to overwrite local modifications. It does not configure a recurring schedule or enable live dispatch.

## Jarvis integration status
The prompt is reference material for a monitoring role; copying it does not automatically register it as Jarvis's active system prompt, start a worker, or create a 24/7 schedule. Those require a separate reviewed integration and verification.
