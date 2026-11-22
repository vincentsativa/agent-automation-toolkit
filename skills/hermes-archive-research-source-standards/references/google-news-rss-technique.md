# Google News RSS Technique (reliable live-source fetch from cloud IPs)

Proven July 2026 during the DeepSeek V4 "when is it due out" session. The user
demanded a live answer after the agent refused to search and then gave a
confident WRONG answer (conflated the V4 preview with the full/GA release).

## What fails from cloud IPs
- Google Search HTML, CAPTCHA wall immediately.
- DuckDuckGo HTML (`html.duckduckgo.com/html`) and Lite (`lite.duckduckgo.com/lite`), return empty / no results.
- Bing News HTML, file not even written (blocked/empty).

## What works
Google News RSS via curl. Returns parseable XML, no CAPTCHA for this endpoint.

```bash
curl -s -A "Mozilla/5.0" \
  "https://news.google.com/rss/search?q=QUERY&hl=en-US&gl=US&ceid=US:en" \
  -o out.xml
grep -oiE '<title>[^<]+</title>' out.xml      # headlines = fast state summary
grep -oiE '<pubDate>[^<]+</pubDate>' out.xml   # recency check
```

The browser tool hitting `news.google.com/search?q=...` HTML also works when
curl is blocked, but RSS + grep is faster and machine-readable.

## Query strategy for release-status questions
Run several QUERY variants and cross-read the titles. The headlines themselves
reveal the stage of the release:
- `"V4 preview release date"`  -> confirms a preview exists
- `"V4 full release"`          -> finds GA/full-launch coverage
- `"V4 official launch July"`  -> pins the GA window

## Key lesson encoded in SKILL.md
- A PREVIEW is not a RELEASE. Report GA date as the answer to "when is it due
  out", and separately flag the preview as already available.
- The user will not tolerate: (a) refusing to search when told to, or
  (b) a wrong launch-status claim after live searching.

## DeepSeek V4 result (July 7, 2026)
- V4 Preview: already out (CNBC, TechCrunch, DW, Reuters confirmed).
- V4 Official/GA launch: scheduled mid-July 2026 (TechNode, Pandaily,
  Crypto Briefing, finance.biggo.com all converge on "mid-July"). No single
  exact calendar date announced publicly.
