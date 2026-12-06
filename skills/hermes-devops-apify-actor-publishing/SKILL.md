---
name: apify-actor-publishing
description: Vet and launch paid Apify Store Actors.
version: 1.0.0
author: Hermes Agent
license: MIT
trigger: "Vinny asks whether an agent/automation marketplace is worth selling on, wants Actor ideas, or wants to publish, price, or promote something on the Apify Store."
metadata:
  hermes:
    tags: [apify, marketplaces, monetization, scraping]
    related_skills: [scrapling, email-sender]
---

# Apify Actor Publishing

How to judge whether an Actor can earn, pick a niche, and ship it. The store is a real payout channel, so the job is never "is this legitimate?" but "is this niche already owned, and does anyone run it twice?"

## When to Use

- He asks whether a marketplace (Apify, toku, swarms, agent.market) is legitimate or worth selling on.
- He wants Actor or product ideas for the store, priced and vetted.
- He wants to publish, price, or promote an Actor he is building.
- He asks what an Apify fee, commission, or payout rule actually is.

## Business facts to state correctly

Verify against `docs.apify.com/actors/monetize` before quoting any of these, then state them plainly.
- Commission is 20% of Actor revenue. Listing and hosting cost nothing, and Apify charges nothing when an Actor earns nothing.
- Platform usage (compute, proxies, storage) is deducted from the payout on pay-per-event Actors, so underpricing can reach negative profit. Never present revenue as profit.
- The Creator plan includes $500 of prepaid usage for the first six months, which covers development and testing.
- Payouts run monthly through the console's Manage payouts flow. There is no fee to list and no tokenization program; the only "token" in the docs is a prepaid credit an outside agent buys to pay for a run.

## Step 1: Prove the niche is open before writing code

Run `scripts/store_probe.py <term> [<term> ...]`. It pages the public store search API and counts exact phrase hits across up to 300 results per term.

Read the counts this way:
- 0 exact hits in 300 scanned: open. Ship it, and say "0 hits" in the report.
- 1 to 4 exact hits: thin. Differentiate on output quality and say who the incumbents are.
- 5 or more: occupied. Do not propose it as a gap; either skip it or name it as a crowded market.

Never call something a gap off a single fuzzy search page. The store search is fuzzy, so a phrase query returns mostly unrelated Actors, and the raw count says nothing until you filter for the phrase yourself.

## Step 2: Pick a niche with repeat runs

The money is in Actors people run on a schedule, not Actors they try once. Prefer jobs that produce a diff or a watch (drift, change detection, regression, price moves) over one-shot data dumps.

The classic public-records and platform niches are all occupied by multiple established Actors: OFAC and sanctions screening, NPI provider data, VIN lookups, recall feeds, lobbying filings, court dockets, new LLC filings, building permits, trade-license verification, delinquent tax liens, status page monitors, terms-of-service and subprocessor watchers, AI crawler and llms.txt checkers, and tariff/HTS lookups. Entering one of those means out-marketing an incumbent on day one.

## Step 3: Build and publish

1. Account, then Creator plan so testing draws on the prepaid credit.
2. `npm install -g apify-cli`, `apify login`, `apify info`.
3. `apify create <name>` with the Python template, then `apify run` locally.
4. Define the input schema first, and store per-user state (baselines, snapshots) in the key-value store keyed by user, never on local disk.
5. Test against at least ten real inputs, including a dead endpoint and a malformed response, before publishing.
6. Publication tab: enable pay-per-event and define the charged events explicitly instead of accepting defaults.
7. README: one paragraph on what it does, an input example, the exact event that gets charged, a sample output row, and every limit stated up front. The docs require limits to fail gracefully with a clear message rather than crashing or looking like a bug.
8. `apify push`, keep it private, dogfood it for a week, then submit for Store review and list it.

## Step 4: Price it like a utility

Per-event pricing on developer tools typically lands between $0.50 and $5 per thousand events. Price the unit the buyer already thinks in (per server checked, per case evaluated, per thousand rows) and keep one higher tier for the expensive path (LLM-judged scoring, browser rendering).

## Step 5: Market it where the buyer already is

One page per Actor, a launch post to the technical audience, and a single screenshot of a real diff or report on a well-known target. The artifact is the pitch; feature lists are not.

## Reporting to Vinny

- Ideas go in an emailed `.txt` attachment, not chat prose. Ruled sections, ALL-CAPS headings, indented blocks, blank lines, body paragraphs as one unwrapped line each.
- Every idea carries: what it does, who pays, the saturation evidence with counts, the price model, and build effort.
- Include a short ruled-out list with reasons and counts. It proves the ideas were chosen against the store rather than invented.
- State honestly where a neighbor exists (for example, one reseller-only pricing scraper against a direct-provider tracker) instead of claiming a clean field.

## Support files

- `scripts/store_probe.py`, pages the public store search API and prints exact phrase-hit counts per term.
- `references/store-saturation-probe.md`, API shape, fuzzy-search behavior, and how to interpret a count.
