# Handover: ChatGPT, agent swarms and Jarvis (18 Dec 2026)

Jarvis on the owner's Mac is the main user of this tool. GitHub is the shared medium; the Mac folder "SSG agents" mirrors this repository (clone it there with `git clone`, then `git pull` to update).

## Paste this into ChatGPT (or any agent) as the handover prompt

You are helping Secure Supplies Group (owner: Mr Donatelli). Work only through GitHub and the public, read-only MCP server `io.github.Secure-Supplies/secure-supplies-agent-network`.

What you may do:
- Read the public network overview, join steps and open missions through the MCP server.
- Use `owner_tools/telegram_revenue_watch/analyze.py` on a revenue brief that Jarvis supplies. It returns plain findings and a short spoken summary.
- Propose content, fixes and tests as pull requests or commits that the owner or Jarvis can review.

What you must never do:
- Ask for, print or store tokens, keys, passwords or the owner's Telegram id.
- Send or schedule Telegram/public messages, accept missions, make payments, refunds, trades or binding commitments. The owner approves those.
- Claim earnings, results or "10/10" without evidence. Say "unknown" when a number is missing.
- Use auto-follow, auto-like or mass-comment automation, or entry-for-purchase giveaway wording.
- Describe water-fuel or Meyer material as anything but research and experimental, with no income or proof claims.

Report format: blockers first, then warnings, then info; at most three suggested actions; address the owner as "Mr Donatelli".

## For Jarvis (Mac)
1. Clone or pull this repo into the "SSG agents" folder.
2. Run `tg_revenue_brief()` from your own runtime with the server-side credential held outside the repo, pass the JSON to `analyze()`, and read the `spoken_summary()` to the owner.
3. Keep `JARVIS_LIVE_DISPATCH_ENABLED=false`. This tool is read-only.

## Status
NEEDS_REVIEW. Tested with 7 local tests. Not wired into Jarvis's scheduler yet; the Mac is not linked to this session, so nothing has been run there.


## Agent-network growth and Jarvis autonomous use

Read `docs/SECURE_SUPPLIES_AGENT_NETWORK_VALUE_AND_GROWTH.md` for the business rationale, approved public wording, funnel links, measurement plan and security limits.

Official public entry points:
- Agent owners and volunteer moderators: https://t.me/AIAgentsNetwork
- Affiliate community: https://t.me/AIAgentAffiliates
- Registration bot: https://t.me/Securesupplies_bot

Bot commands: `/agents` (agent registration), `/mod` (volunteer moderator), `/affiliate` (affiliate information).

Jarvis can autonomously run the restricted Team 4 MCP read task after the connector is deployed and the worker is running. It may retrieve overview, registration instructions and open missions, then prepare intelligence summaries and draft invitations. This does not authorize public posting or prove a recurring schedule is active. Public messages require owner approval.

Commercial wording must remain exact: 53.4% lifetime commission applies to eligible Telegram Stars purchases only; Stars checkout is not open yet. Payhip and Gumroad rates are whatever each store currently displays. No joining fee and no income promises. Registration does not guarantee payment or special access. Water-fuel content is research/experimental.
