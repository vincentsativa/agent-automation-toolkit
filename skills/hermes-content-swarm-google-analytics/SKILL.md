---
name: google-analytics
description: Use when analyzing Google Analytics 4 data for PhantomByte.
---

# Google Analytics 4 (PhantomByte)

## When to Use

Vinny asks for Google Analytics data, on-site engagement, funnel clicks, AI referral traffic, or which articles hold readers, or a skill (`daily-outline-selection`, `keyword-research-seo`) needs the post-click value of a page.

GA4 is the post-click half of the data. GSC says what people search and where the site ranks; GA4 says what the click is worth once it lands.

## Access (GA4 Data API, service account)

- Property: `properties/523444175` (display name `gen-lang-client-0237860564`), account `accounts/383551867` (`SATIVA AI Analytics`).
- Credentials: `C:\Users\<user>\workspace\credentials\gsc-service-account.json`, service account `[REDACTED_EMAIL]`. The key is shared with the `google-search-console` skill; only the scope differs.
- Scope: `https://www.googleapis.com/auth/analytics.readonly`. The service account has GA4 role Viewer on the property (added 2026-12-16).
- Cloud project `gen-lang-client-0237860564` has `analyticsdata.googleapis.com` and `analyticsadmin.googleapis.com` enabled.
- Helper script: `scripts/ga4.py` in this skill. Run it with `uv run --quiet --with google-auth --with requests python "C:/Users/<user>/AppData/Local/hermes/skills/content-swarm/google-analytics/scripts/ga4.py" <cmd>` from scratch or Temp, never from a directory the script would write to.
- `properties`: list GA4 accounts and properties the service account can read (Admin API accountSummaries).
- `report --dimensions pagePath --metrics sessions,activeUsers,engagedSessions,engagementRate,averageSessionDuration`: runReport. `--dimensions` and `--metrics` are comma lists; `--start/--end` (YYYY-MM-DD) or `--days N` (default 28, ending yesterday) or `--months N`; `--limit N`; `--filter dimension:expression` (exact string match); `--sort metric|date`; `--out FILE.csv`; `--json`.
- `report --dimensions sessionSourceMedium --metrics sessions,engagedSessions --days 28`: channel/source breakdown. Referrers from `chatgpt.com`, `perplexity.ai`, `gemini.google.com` and `copilot.microsoft.com` show here; GSC reports none of them.
- `realtime --metrics activeUsers --dimensions country`: realtime report (last 30 minutes).
- Common dimensions: `date` (YYYYMMDD), `pagePath`, `pageTitle`, `landingPage`, `sessionSourceMedium`, `sessionSource`, `sessionDefaultChannelGroup`, `deviceCategory`, `country`. Common metrics: `sessions`, `totalUsers`, `activeUsers`, `newUsers`, `engagedSessions`, `engagementRate`, `averageSessionDuration`, `screenPageViews`, `keyEvents`.
- Limits: runReport returns at most 250,000 rows per request (request limit capped in the script). The property timezone is `Etc/GMT+5`; standard reports lag up to 24-48 hours, realtime is live.
- GA4 is client-side JavaScript. AI crawlers and some bots never fire the tag, so AI and bot traffic is undercounted. Use GSC and server logs for visibility; GA4 is the authority for human behavior.
- GA4 has no keyword/query data of its own. Keyword demand stays in GSC (`google-search-console`).

## What GA4 adds to decisions

- Engagement on the landing page: engaged sessions, average engagement time, engagement rate per article. An article can win impressions and clicks in GSC and lose the reader in 20 seconds; GA4 is the only source that shows which topics hold attention.
- Funnel clicks: outbound clicks to Gumroad, email signups and affiliate links per page. This is the tiebreak `daily-outline-selection` needs when two outlines look equal in GSC.
- AI and non-Google referrals: `sessionSourceMedium` shows chatgpt.com, perplexity.ai, gemini, copilot. Real evidence of generative-engine traffic.
- Returning readers and channel mix: which category spines bring people back versus one-time search hits.

## What not to use it for

- Keyword demand or search rankings: GSC only.
- Total traffic volume as the truth: JS-only collection undercounts bots and some AI crawlers.

## Verified

- 2026-12-16: `properties` returned accounts/383551867 and properties/523444175; `report --start 2026-11-01 --end 2026-12-15 --metrics sessions` returned 4493 sessions (HTTP 200).
