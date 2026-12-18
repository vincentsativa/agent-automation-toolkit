# Google Analytics 4 (PhantomByte) - where it lives and what it adds to decisions

## Property identifiers

- GA4 account: `SATIVA AI Analytics` (account id 383551867).
- GA4 property: name `gen-lang-client-0237860564`, property id 523444175, URL `https://analytics.google.com/analytics/web/#/a383551867p523444175/admin`.
- Measurement ID loaded on the articles: `G-PDQCZE09E4`. The tag is installed on the article pages, so data is being collected.

## Access: GA4 Data API (service account)

- The GSC service account (`C:\Users\<user>\workspace\credentials\gsc-service-account.json`, `[REDACTED_EMAIL]`) has GA4 role Viewer on property 523444175 since 2026-12-16.
- Cloud project `gen-lang-client-0237860564` has `analyticsdata.googleapis.com` and `analyticsadmin.googleapis.com` enabled.
- Script: `google-analytics/scripts/ga4.py` (new `google-analytics` skill). Scope `analytics.readonly`; commands `properties`, `report`, `realtime`.
- The live Chrome window (`computer_use`, window titled "Analytics - Google Chrome") is the fallback for what the API does not return, e.g. Explorations and UI-only views. The automation browser (CDP 9223, browser_exec) is a signed-out profile and redirects to accounts.google.com. Never ask which Google account to use.
- Capture with `computer_use` passing `pid` and `window_id` from list_windows. Capture elements come back in native desktop coordinates; element clicks use the element index, coordinate clicks use screenshot pixels.

## What GA4 adds that GSC cannot see (use for decisions)

- Engagement per landing page: engaged sessions, average engagement time, scroll depth. Tells whether a topic that gets impressions actually holds the reader.
- Funnel clicks: outbound clicks to Gumroad, email signups, affiliate links, per page. Separates a keyword that brings traffic from one that makes money.
- AI and non-Google referrals: referrers from chatgpt.com, perplexity.ai, gemini, copilot. GSC reports none of them; this is the only direct view of generative-engine traffic.
- Returning readers and channel mix per category spine.

## What GA4 does NOT add

- Keyword demand. GA4 has no query data of its own; query reporting exists only through the GSC link in GA4, which re-displays GSC. Use GSC (`scripts/gsc.py query --dimensions query`) for demand, never GA4.
- Coverage. GA4 is client-side JavaScript: most AI crawlers, scrapers and blocked scripts never fire. GSC and server logs are authoritative for visibility; GA4 is authoritative only for human behavior after the click.

## Where the signals go

- `daily-outline-selection`: per-article engagement and conversion clicks are a secondary tiebreak beside GSC impressions when two outlines look equal on the four lenses; GA4 evidence never overrides a structural blueprint.
- `keyword-research-seo`: landing-page conversion value can weight a target, never the keyword selection itself. No GA4 number ever goes in a tier entry.
- `google-search-console`: GSC-only skill. GA4 readings stay out of its GSC tables; this file is the access and usage note.
