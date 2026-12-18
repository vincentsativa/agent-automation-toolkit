---
name: hermes-web-search-setup
version: 1.0.0
description: Use when setting up a Hermes web search backend or API key.
---

# Hermes Web Search Backend Setup

## When to Use

Use when Vinny asks whether a search API is configured, or says to set one up or switch backends (Keenable, Brave, Firecrawl, Exa, Parallel).

## Where things live

Windows paths shown; same layout under `~/.hermes/` on Linux/WSL.

- **Profile config:** `C:\Users\<user>\AppData\Local\hermes\profiles\<profile>\config.yaml`, `web:` block (`backend`, `search_backend`, `extract_backend`). Edit only the profile the session runs as (named in the session banner); the default profile has its own copy.
- **Profile secrets:** same directory, `.env`, one line per key: `<PROVIDER>_API_KEY=...`. Provider lookup goes through `provider_env` -> `get_env_value`, which reads the profile `.env` live, so a new key works without restarting the gateway.
- **Provider contract:** `hermes-agent/plugins/web/<provider>/provider.py` and `plugin.yaml` name the env var (`KEY_ENV`), URL, header, and body fields. Read the body field names there before testing with curl.
- **Enabled plugins:** `plugins` entries in config.yaml, e.g. `keenable: allow_tool_override: false`.

## Procedure

1. Answer "is it set up?" from the two profile files only: the `web:` block in `config.yaml` and the key line in `.env`. One small terminal call.
2. No key -> get one from the provider console with `browser_exec(local=True, session='<provider>')`, which uses Vinny's real browser profile where he is usually already logged in. Existing keys are masked in the list; click Create key and copy the full secret from the once-only reveal.
3. Append the `<PROVIDER>_API_KEY=<secret>` line to the profile `.env` with terminal (`printf ... >> file`).
4. Verify twice: direct curl against the provider endpoint (200 + results) and one Hermes `web_search` tool call (results returned). Report only what those two checks returned.

## Keenable specifics

- Search: `POST https://api.keenable.ai/v1/search`, headers `X-API-Key: <key>` and `Content-Type: application/json`, body `{"query": "...", "max_results": N}`. `limit` is the wrong field name and returns 400.
- Fetch/extract: `GET https://api.keenable.ai/v1/fetch?url=<encoded>` with the same `X-API-Key` header.
- Console: `https://app.keenable.ai/console/api-keys`. Keys render masked (`keen_..._...`); Create key shows the plaintext once. Org rate limit is shown on that page (default 10 req/s).
- Keyless free tier works with no key. Setting `KEENABLE_API_KEY` turns off keyless mode and gives keyed limits.

## Pitfalls

- **No recursive grep over the hermes tree.** `grep -r` under `$LOCALAPPDATA/hermes` walks thousands of files (backups, installs, caches), exhausts the foreground window, gets backgrounded, and the reply hangs while Vinny waits. Read the named profile files directly.
- **A 400 from the API is usually a wrong field name.** Copy the request body shape from `provider.py`, not from memory or marketing docs.
- **Never echo the secret in the reply.** Report the env var name plus `set` or a masked prefix/suffix only.
- **Scope:** the active profile's `.env` is the target. Do not write keys into the default profile, and never into a repo or skill file.
