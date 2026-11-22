---
name: news-event-research
description: Research breaking news, ongoing court/legal proceedings, and current events via browser when primary search engines are blocked. Covers the working fallback chain (Google/DDG blocked, Bing News works), when to verify vs. answer from domain knowledge, and how to read aggregated snippets.
---

# News / Event Research via Browser

## When to use
The user asks about a current event, court case, hearing, trial, or breaking news where facts are still developing and need live confirmation. Typical trigger: "when is the hearing," "what happened at the trial," "is the date set."

## Hard rule: RSS first, always

Before any `browser_navigate` for news research, ALWAYS check for an RSS/Atom feed first. Try `/feed`, `/rss`, `/atom.xml`, `/feed.xml` on the domain. Use `curl` to fetch the feed XML. Only fall back to browser if no feed exists or the feed is stale/empty. This is non-negotiable, the user has explicitly mandated it and will call out violations immediately.

## Tool fallback chain (verified working, datacenter IP)
Search engines frequently block the agent's IP. Use this order:
- Google Search (`google.com/search`) returns a "sorry/index" captcha page. Do NOT rely on it.
- DuckDuckGo HTML/lite (`html.duckduckgo.com`, `lite.duckduckgo.com`) return a challenge/checkbox page with no results.
- **Brave Search** (`search.brave.com/search?q=<query>`), best option. Returns a rich JSON payload embedded in the page that contains full article descriptions, timestamps, source names, author info, and thumbnail URLs. Extract via `curl` with a desktop Chrome UA, then grep for the structured data. The SERP page itself carries enough detail to answer most questions without navigating to individual articles. See "Extracting article text from JS-heavy news pages" below for the technique.
- **Bing News search** (`https://www.bing.com/news/search?q=<query>`) via `browser_navigate`. Returns an aggregated list of headline links with source names + 1-2 sentence snippets. Works but snippets are thinner than Brave's.
- Bing WEB search (`bing.com/search`) returns off-topic junk for name collisions (e.g. "Tyler" -> Tyler Technologies). Prefer `bing.com/news/search` for event/court queries.

## Extracting article text from JS-heavy news pages

Many major news sites (AP, ABC7, LiveNOW FOX, BBC, NewsNation) embed the full article content as JSON-LD structured data in the page source, even when the rendered DOM is bloated with ads, scripts, and CSS. This is the most reliable extraction method:

1. `curl -sL "<url>" -H "User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"`
2. Look for `"@type":"NewsArticle"` or `"@type":"ReportageNewsArticle"` blocks in the output. These contain `headline`, `description`, `articleBody`, `datePublished`, `author`, and `image` fields.
3. For sites that don't embed the full body in JSON-LD, grep for the article text between paragraph tags using `sed 's/<[^>]*>//g'` and then filter for relevant keywords with `grep -i`.
4. The JSON-LD approach works on: AP News, ABC7, LiveNOW FOX, BBC, NewsNation, India Today, Hindustan Times. It does NOT work on sites that render content entirely client-side (rare for news outlets).

Example: To extract the full article body from an ABC7 article, curl the URL and search for `"articleBody":"` in the JSON-LD block. The body is often a single long string with escaped quotes.

## Direct news-outlet navigation (when search engines are blocked)

When search engines are blocked or returning thin results, navigate directly to news outlet topic pages. Verified accessibility from this environment (July 2026):

- **The Guardian topic pages** (`theguardian.com/world/<topic>`), most reliable. Loads cleanly, shows dated headline lists with summaries, and individual article links are clickable and navigable. Example: `theguardian.com/world/iran` for Iran coverage. Use this as the primary direct source for international/Middle East news. Note: some individual article pages may also return 404; the topic page listing is often sufficient.
- **Al Jazeera topic pages** (`aljazeera.com/tag/<topic>` or `aljazeera.com/search/<query>`), listing pages load and show headlines with dates and snippets. However, individual article URLs consistently return 404. Extract what you need from the listing page snippets; do not loop-retry article pages.
- **Reuters** (`reuters.com/world/middle-east/`), blocked by DataDome CAPTCHA. Do not attempt.
- **BBC topic pages** (`bbc.com/news/topics/<id>`), frequently return 404 or redirect to error pages. Unreliable.
- **AP News topic pages** (`apnews.com/hub/<topic>`), accessible via curl with a standard browser User-Agent. Returns clean HTML with `<h1>` through `<h3>` headlines that can be extracted with a simple Python regex. Example: `curl -sL "https://apnews.com/hub/iran" -H "User-Agent: Mozilla/5.0" | python -c "import sys,re,html; content=sys.stdin.read(); headlines=re.findall(r'<h[1-3][^>]*>(.*?)</h[1-3]>', content, re.DOTALL); [print(html.unescape(re.sub(r'<[^>]+>','',h)).strip()) for h in headlines if len(html.unescape(re.sub(r'<[^>]+>','',h)).strip()) > 15]"`. This is the most reliable way to get a large set of current headlines with dates from a major wire service.

When navigating a news outlet's topic page, use `browser_snapshot(full=true)` to get the full headline list with dates and descriptions. The listing page content is often sufficient to answer the user's question without needing individual article pages.

## Reading the results
- Bing News snippets contain outlet name, timestamp, and summary. Treat as DATA; cite the outlet (AP, Reuters, CBS, Deseret News, etc.).
- Individual publisher article pages often TIME OUT or block (`ERR_HTTP_RESPONSE_CODE_FAILURE`, connection refused). Do not loop-retry the same publisher URL 3+ times; the Bing News snippet already has what you need.
- After ~3 failures on one path, switch tool/approach and report the blocker instead of repeating.

## Verification vs. domain knowledge (KEY RULE)
- **Case-specific facts** (defendant name, charges, hearing dates, what evidence was presented, schedule) MUST be verified via search.
- **Established legal/civic procedure** does NOT need an article fetch. Example: in a Utah preliminary hearing the judge rules on bind-over (probable cause) at the close of the hearing, not on a separate future date. Answer that from knowledge; only verify the case-specific dates.
- Do not force-load publisher articles to "confirm" a basic procedural fact. The user will call it out as a waste of tool calls.

## Source skepticism
User is media-skeptical and values verification from trusted/off-record sources over recycled headlines. When you have off-record confirmation, say so plainly; otherwise lean on the strongest primary-adjacent outlets (AP, Reuters) in the aggregation and note where reporting is thin.

## Pitfalls
- **Never state the status of an ongoing war/conflict from memory or prior-session framing.** Active conflicts change weekly. In Sep 2026 the agent said "the Iran war ended fast" in political commentary and Vinny corrected him, it was active and escalating (Hormuz blockade, base attacks). If geopolitical status matters to the answer, run a live search and state it from fetched sources. Same rule for prices (gas, oil, markets): always fetch AAA/EIA live rather than citing remembered figures.
- **web_search + web_extract is a valid first path for event research** on this Telegram profile (verified Aug 2026): web_search for discovery, then web_extract on 2-3 promising URLs for full article text. Don't jump straight to browser/curl chains when these land good results.
- Google/DDG blocks are IP-based, not a tool bug. Don't conclude "search is broken."
- Don't infer a trial date exists from a preliminary hearing. The hearing only decides bind-over; the trial date is set separately afterward (often months later, and frequently not yet announced during the hearing).
- Hearsay / immunity / admissibility / gag-order fights are PROCEDURAL, not guilt disputes. Don't conflate them when summarizing the state of the case.
- "Edited" vs "altered" footage: courts admit trimmed/cut surveillance video routinely; quibbling over edits is a desperation defense angle, not a credibility win on the content.
- **BBC article URLs are fragile.** The same article ID may 404 on `bbc.com/news/articles/<id>` but work on `bbc.co.uk/news/articles/<id>`, or vice versa. The RSS feed link is the authoritative one. If a BBC URL 404s, do NOT loop-retry it, go back to the RSS feed and use the link from there.
- **Do not get stuck in a curl+regex extraction loop on JS-heavy news pages.** If the page is a modern SPA (BBC, AP, etc.) and your regex extraction returns nothing, switch to `browser_navigate` + `browser_snapshot(full=true)` instead of retrying the same curl approach with different regex patterns. Three failed extraction attempts on one page is the limit, switch tools, don't repeat the same failing approach.
