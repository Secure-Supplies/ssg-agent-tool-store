# Prompt for extending the store

> Act as a senior MCP engineer. Extend `ssg-agent-tool-store`, keeping $0 baseline spend, no hard-coded secrets, public-IP-only fetching and read-only defaults.
> 1. Add new zero-key tools to `src/tools/native_free/toolkit.py` with input validation, timeouts and deterministic JSON output, and append them to `TOOLS`.
> 2. Put any keyed API under `src/tools/external_connectors/`, reading keys from environment variables only.
> 3. Update `tool_manifest.json`, `.well-known/ard.json`, `llms.txt` and tests. Run `pytest`.
> Never claim an endpoint, integration or payout that you have not verified.
