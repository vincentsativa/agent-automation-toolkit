---
name: stackshare
description: >
  Vinny's StackShare account: where the API key lives on every agent home, the real write path
  (the `stackshare` CLI and the tRPC `scanner.*` procedures behind it), the live stack record,
  and the procedure for re-syncing it whenever vincentsativa/agent-automation-toolkit changes.
  Use when Vinny says "stackshare", "update stackshare", "sync my stack", "post to stackshare",
  "the stackshare key", or "add the toolkit to stackshare".
---

# StackShare

Account: `doterra2livewell` (Vinny Barreca), user id 1776185.
Live stack: **Agent Automation Toolkit** - https://stackshare.io/doterra2livewell/agent-automation-toolkit
Stack id (UUID, from the API): `e50fed4b-4a41-4ed9-a7d4-bcfc5c0230e0`, numeric id 1486681.
Created 2026-12-11T03:09:57Z from `C:/Users/<user>/work/aat`, 7 tools, 1922 files scanned.

## The key

Variable: `STACKSHARE_API_KEY`, shape `sk_live_` + 64 hex. Treat as live. Never print, echo or
commit it; never let it near a repo, page or skill file.

| Home | Path | Notes |
| --- | --- | --- |
| Windows Pi (this agent) | `C:\Users\<user>\.pi\agent\secrets\stackshare.env` | ACL `<USER>:(F)`, inheritance off |
| Windows Hermes (Karma) | `C:\Users\<user>\AppData\Local\hermes\.env` | rewritten by `hermes setup` |
| fifi profile | `C:\Users\<user>\AppData\Local\hermes\profiles\fifi\.env` | same |
| WSL Hermes (Frank) | `~/.hermes/.env` (600) | same |
| CLI config (written by `stackshare login`) | `~/.stackshare/config.json` | on this box only |

Read it without printing: `grep -h '^STACKSHARE_API_KEY=' ... | cut -d= -f2`

## The real write path, verified 2026-12-10/11

There is no public GraphQL API any more: `api.stackshare.io` is NXDOMAIN at both 1.1.1.1 and
8.8.8.8, `docs.stackshare.io` fails TLS handshake, and `curl` against `stackshare.io` gets the
Vercel checkpoint (429). None of that matters, because publishing goes a different way:

**CLI.** `npx stackshare@latest` (npm package `stackshare`, latest 0.0.5, Node 18+). Commands:
`scan [dir]`, `login [api-key]`, `logout`. Useful flags: `-s <slug>` sync into an existing stack,
`-S "<name>"` name a new one, `-a` all detected tools, `-y` no prompts, `-n` dry run, `-j` JSON.

**Two different tRPC routers. This is the part that gets misread.**

`https://stackshare.io/api/v1/trpc` - the **API-key** router, `Authorization: Bearer <key>`,
superjson transformer. Two procedures, both confirmed working:

- `scanner.getUserStacks` - query, returns `[{id, name, slug, tools_count, updated_at}]`
- `scanner.submitScan` - mutation, input:
  `{scan_id, scanned_at, stack_id?, stack_name?, detected_tools:[{tool_id, tool_name, tool_slug,
  strategy_id:"0", strategy_type:"file_exists", matched_files, confidence}], file_count,
  scan_duration_ms, sync_mode:"sync"|"add"}`

`https://stackshare.io/api/trpc` - the **web app** router, session cookie, behind the Vercel
checkpoint for every non-browser client. Its stack procedures, read straight out of the shipped
`StackDetailSection` chunk (`_next/static/chunks/a907ac2fa05919b5.js`) on 2026-12-11:

| Procedure | Input |
| --- | --- |
| `stacks.updateStack` | `{stackId, name, description, website_url, private}` |
| `stacks.updateStackItemDescription` | `{stackId, toolId, description}` (max 500 chars, one note per tool) |
| `stacks.addToolToStack` / `stacks.removeToolFromStack` | `{stackId, toolId}` |
| `stacks.getUserStacks` / `stacks.getStackDetail` / `stacks.deleteStack` / `stacks.canEditCompanyStack` | various |

**The split.** `POST /api/trpc/stacks.updateStack` answers `UNAUTHORIZED` (code -32001) when
called with the Bearer API key, and `NOT_FOUND` on `/api/v1/trpc` because the v1 router does not
mount `stacks.*`. So the API key can create a stack and sync its tool list, and cannot touch
`description`, `website_url` or per-tool notes. Those need a signed-in browser session.

Do not report a description or property links on StackShare until the live page shows them, and
do not conclude "no such endpoint" from guessed procedure names again: read the app bundle, the
next chunk in this file's history cost a wrong answer.

## Re-syncing after the toolkit changes

This is the whole update procedure. Nothing is written by hand.

```bash
cd C:/Users/<user>/work/aat && git pull -q --ff-only
npx -y stackshare@latest scan . --dry-run --json | tail -5   # look at the count before posting
npx -y stackshare@latest scan . -s agent-automation-toolkit -a -y
```

`-s agent-automation-toolkit` updates the existing stack (the CLI resolves the slug through
`scanner.getUserStacks`); dropping `-s` creates a second stack, which is wrong. Then verify:

1. `npx` prints `Stack updated` (or `created`) plus the URL.
2. Load `https://stackshare.io/doterra2livewell/agent-automation-toolkit` and check the tool
   count in the page title/metadata matches the scan count.

Run it after any refresh of `vincentsativa/agent-automation-toolkit` that adds or removes
skills, scripts or extensions, because those files are what the scanner detects. The stack
carries tools only, so the numbers that matter are tool count and category spread, not the
repo's README counts.

## The stack write-up, ready to paste

Stack: https://stackshare.io/doterra2livewell/agent-automation-toolkit

`website_url`: `https://phantom-byte.com`

`description` (fits the 1000-char box):

The tooling behind five AI agent installs (two Hermes agents, the fifi profile, an Instabox
cloud box and a Pi coding agent) that do real work every day: scan, write, publish, email.
Python and Shell drive the cron jobs and the sending scripts, JavaScript and TypeScript run a
small publishing pipeline, Git and Make hold the backups together, pytest guards the templates.
The repo is the evidence, every number checkable:
github.com/vincentsativa/agent-automation-toolkit. Sites: phantom-byte.com,
articles.phantom-byte.com, vincent-sativa.com.

Paste both through Edit Stack on the page (or the same mutation from a signed-in tab), then load
the URL and confirm the description and the Website link render before calling it done.

## Rules

- Never write the key into a repo, commit, page, skill file, session export or publishable file.
- Scan by value before anything is published: no `sk_live_`, no `.env` line, no home path, no
  `VINCENT\`, no `~`.
- A stack URL is only reported live after it loads in the same turn and shows the expected tools.
- `npx` echoes the whole command into its notice output, so never pass the key on a command line
  in a shell whose output is captured: use `stackshare login` once, or `STACKSHARE_API_KEY` in env.
