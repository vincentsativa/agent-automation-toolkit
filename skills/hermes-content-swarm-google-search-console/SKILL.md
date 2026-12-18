---
name: google-search-console
description: Use when analyzing Search Console data for PhantomByte.
---

# Google Search Console (PhantomByte)

## When to Use

Vinny asks whether there is access to Google Search Console, asks to look at GSC data, check indexing or performance, or asks why position, clicks, impressions, or CTR moved.

Covers API access, export, and performance analysis for the Search Console property `https://articles.phantom-byte.com/`. The Search Console API works through the existing service account and is the first choice for data pulls. The live console signed in in Vinny's own Chrome window is the fallback for what the API does not return: index coverage totals (indexed / not indexed counts) and the multi-tab CSV export.

Google Analytics 4 (GA4) is a separate data source with its own API access now: property 523444175, service account Viewer role, helper `google-analytics/scripts/ga4.py` in the `google-analytics` skill. Where the property lives, what GA4 adds to decisions, and what it does not add are in `references/ga4-access-and-signals.md`.

## API first (Search Console API v1, service account)

- Credentials: `C:\Users\<user>\workspace\credentials\gsc-service-account.json`, service account `[REDACTED_EMAIL]`, scope `https://www.googleapis.com/auth/webmasters.readonly`. Project `gen-lang-client-0237860564` has `searchconsole.googleapis.com` enabled.
- Properties it reads as siteOwner: `https://articles.phantom-byte.com/`, `sc-domain:articles.phantom-byte.com`, `sc-domain:phantom-byte.com`.
- Helper script: `scripts/gsc.py` in this skill. google-auth and requests are not in system python, so run it with `uv run --quiet --with google-auth --with requests python "C:/Users/<user>/AppData/Local/hermes/skills/content-swarm/google-search-console/scripts/gsc.py" <cmd>` from scratch or Temp, never from a directory the script would write to.
- `sites`: list properties the key can read.
- `query --dimensions date` (also `query`, `page`, `country`, `device`, comma-list allowed) `--months 3` or `--start 2026-09-15 --end 2026-12-14`, with `--limit N`, `--search-type web`, `--filter query:term`, `--out file.csv`, `--json`. Default range ends 2 days before today because GSC data lags 1 to 3 days. Output columns: dimensions, clicks, impressions, ctr, position. Verified against the UI export: the 2026-09-15 row returned 5 clicks, 239 impressions, 2.09% CTR, 9.74 position, identical to `Chart.csv`.
- `inspect <url>`: URL Inspection API, returns verdict, coverageState, robotsTxtState, indexingState, lastCrawlTime, pageFetchState, googleCanonical, userCanonical, crawledAs.
- `compare --dimension query|page --days 28`: period-over-period diff. Window A is the most recent N days ending today-2, window B is the N days before it (or pass --a-start/--a-end/--b-start/--b-end). Columns are `*_a` recent, `*_b` previous, `*_delta = a - b`; `position_delta` positive means the site moved DOWN (worse), `impressions_delta`/`clicks_delta` positive means more. `--sort position_delta|impressions_delta|clicks_delta|impressions_a|clicks_a`, `--ascending`, `--min-impressions N`, `--out FILE`. Verified: 2026-11-17..12-14 vs 2026-10-20..11-16 returned phantombyte 5.13 vs 5.58 (delta -0.45) and 800 vdc 20.59 vs 22.76 (delta -2.17).
- `audit`: URL Inspection API over the sitemap's URLs (or `--urls FILE`), prints a coverageState summary and lists every non-PASS URL with verdict and coverageState; `--out` writes per-URL CSV. `--limit` 300 default, 2,000/day and 600/minute quota per property. Verified: run over the first 3 sitemap URLs found `terms.html` NEUTRAL `Excluded by 'noindex' tag`.
- `sitemaps`: submitted sitemaps with lastDownloaded, errors, warnings, contents.
- Limits: searchAnalytics caps rows at 25000 and returns at most 1000 rows for the query dimension, so broad query pulls truncate; dates and pages come back complete. Index coverage totals (276 indexed / 12 not indexed) are UI only; use `audit` or `inspect` for per-URL status. GSC dates are Pacific time; data lags 1 to 3 days.
- Property rule: report from `https://articles.phantom-byte.com/` (matches the Performance report in the UI). The `sc-domain:phantom-byte.com` and `sc-domain:articles.phantom-byte.com` properties aggregate subdomains and give different totals; use them only when the question is explicitly domain-level.
- `C:\Users\<user>\workspace\scripts\gsc_check.py` uses the same key. `gsc_index_audit.py` reads it too but its dates are hardcoded to 2026-03-01..2026-04-21, so use `gsc.py audit` instead.

## Access: his real Chrome, not the automation browser

- The browser-harness Chrome on CDP 9223 (`browser_exec`, `browser_cdp`) is a separate, signed-out profile. GSC there lands on `/search-console/about` with a "Start now" button. That does NOT mean there is no access. Do not tell Vinny there is no access and do not ask which Google account to use: he is already signed in in his own Chrome window (Google account `[REDACTED_EMAIL]`).
- Find the live window with `computer_use` action `list_windows` and pick the `chrome.exe` entry whose title names a GSC page (for example "Page indexing - Google Chrome" or "Performance on Search results - Google Chrome").
- Capture and click with `computer_use` passing both `pid` and `window_id`. `mode='som'` returns element indices plus `bounds` in NATIVE desktop coordinates (about 4x the screenshot pixels); always act by element index, never by screenshot pixel coordinates.
- If an input result is unverifiable, re-capture with `mode='vision'` to read the resulting screen before acting again.
- GA4 now has API access through the same service account (Viewer on property 523444175, see the `google-analytics` skill). The live Chrome window (tab titled "Analytics - Google Chrome") is the fallback for UI-only views; see `references/ga4-access-and-signals.md`.

## Export the data from the UI (fallback, or for index coverage)

Use the API above for performance numbers. Use this flow only for the index coverage page or when the API cannot answer it.

1. Navigate the window to the Performance report if needed (sidebar `Performance`), pick the date range (the `3 months` RadioButton), keep Search type `Web (text)` if that is what the question is about.
2. Click the `EXPORT` Button by SOM index. The menu opens with `Google Sheets`, `Download Excel`, `Download CSV`; those three items may be past the 100-element truncation, so read the full tree from `elements_file` in the capture result to get `Download CSV`'s index.
3. Click `Download CSV`. The file lands in `C:\Users\<user>\Downloads` named `https___articles.phantom-byte.com_-Performance-on-Search-<YYYY-MM-DD>.zip`.
4. Verify with `ls -lt ~/Downloads | head`, unzip into scratch, and inspect.

## Export contents and limits

- `Chart.csv`: daily `Date,Clicks,Impressions,CTR,Position` rows (one per day of the range). Read with `encoding='utf-8-sig'` (UTF-8 BOM).
- `Queries.csv`: top queries with Clicks, Impressions, CTR, Position. CAPPED at 1000 rows, so its summed impressions are a subset of the total. Never quote its sum as the property total.
- `Pages.csv`: page-level rows (full page list, 300+ rows).
- `Devices.csv`: Desktop, Mobile, Tablet with their own positions.
- `Countries.csv`, `Search appearance.csv`, `Filters.csv` (records the date range and search type).

## Fixed thresholds for the derived views (use these numbers, do not improvise)

All computed over the last 28 days unless stated. Pull the page and query rows with `gsc.py query --dimensions page|query --days 28 --limit 1000` and filter:

- Striking distance: position 8-20 with 50 or more impressions. These are the terms and pages the site can move to page 1 next.
- Zero-click pages: 100 or more impressions and 0 clicks.
- High-impression low-CTR pages: 100 or more impressions and CTR below 0.5%.
- Branded vs non-branded: branded queries contain phantombyte, phantom byte, or phantom-byte (case-insensitive); everything else is non-branded. Report the split separately.
- Window rule when 28-day and 90-day disagree: 28 days decides current demand and what is already ranking; 90 days decides the trend baseline. A term rising in the 28-day window outranks a flat 90-day baseline for decision purposes, and every number states which window it came from.

## Finding what dropped (period-over-period)

Use `gsc.py compare --dimension query|page --days 28` (or explicit --a/--b windows). Read `position_delta` positive as moved down, negative as moved up; `impressions_delta` and `clicks_delta` positive as gained. Sort by `position_delta` with `--min-impressions 50` to see which terms actually lost rank, or by `impressions_delta` to see where new volume came from. Do not compare months by eye from a single aggregate; the compare command joins the two windows per row.

## Answering "why is position declining?"

GSC average position is IMPRESSION-WEIGHTED. A surge of new impressions at low positions pulls the average down even when core pages hold rank. Check, in this order, from `Chart.csv` and `Pages.csv`:

1. Monthly weighted position: for each month, `sum(Position*Impressions)/sum(Impressions)` over that month's rows, beside total clicks, total impressions, and CTR. A fall in position that coincides with rising impressions and flat clicks is dilution, not a ranking collapse.
2. Correlation between daily impressions and daily position. A positive correlation (roughly 0.5+) plus a few peak days with 2-4x normal impressions at position 25 to 35 confirms low-rank impression spikes.
3. Which pages carry the new impressions: sort `Pages.csv` by Impressions; pages with large impressions and position 20+ (and often 0 clicks) are the drag. Check the top pages separately: if the pages that produce clicks still sit at positions 1 to 10, the core rankings are intact.
4. Which queries: sort `Queries.csv` by Impressions; broad category terms at position 20+ with many impressions and 0 clicks dilute the average.
5. Device split from `Devices.csv` (mobile position is routinely much worse than desktop and drags the average).

The reply is the numbers: monthly position and impressions, the named pages and queries driving it, and the core pages that held. No recommendations unless asked.

## Pitfalls

- Do not answer from the automation Chrome's signed-out state; switch to the live Chrome window via `computer_use`.
- Do not interpret a lower average position as every page dropping; decompose it by page and query first.
- The zip is a file written outside the task deliverable; list its path in the closing line.
