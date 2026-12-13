# Build notes (13 December 2026)

## Source material
Three drafts supplied by the owner: implementation plan and prompt, repository structure and announcement, starter code and discovery files.

## Changes from the drafts
- Server uses the official `mcp` 2.x SDK (`MCPServer`), not `fastmcp`.
- URL guard now checks every resolved address, redirects and the connected peer.
- Feeds with a DTD are refused (entity expansion).
- HTTP binds to 127.0.0.1 by default.
- `tool_clean_tracking_url` replaces an existing `ref` only when you pass one.
- Endpoint claims for `securesupplies.us/mcp` removed: nothing is deployed there by this work.
- A2A agent card not published: this is an MCP server and does not implement A2A.
- "Partner rev-share" and "priority placement" wording removed: it conflicts with the agent network's commercial referral rules.
- `ai-catalog.json` alias omitted: ARD calls it legacy.
- Stdio and HTTP transports share one `app.py`.

## Not verified
- The Facebook Reel (https://www.facebook.com/share/r/1EBMTXbshM/) was not watched. "Apple Fire" could not be identified; FireAPI is an assumption. Paste the transcript to map its features.
- FireAPI connector: not run against the live service.
- Fetch tools: tested against a local server only, not the public internet.
- Dockerfile: not built.
- iPhone Shortcuts: the JSON-RPC call was tested with curl, not on a phone.

## Next
1. Choose a host and add authentication, then publish the endpoint in `ard.json` and `llms.txt`.
2. Resolve which affiliate rates are current: the network's JOIN.md / llms.txt quote 40% and 50%, while its README says no rate may be advertised without a written programme.
