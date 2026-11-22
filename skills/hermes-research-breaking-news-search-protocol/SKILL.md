---
name: breaking-news-search-protocol
description: Protocol for finding breaking/current news without getting stuck on stale or depth-focused sources.
trigger: any query about recent events, meetings, decisions, or "any word on..." type questions.
---

# Breaking News Search Protocol

## Rule 1: Lead with breadth, not depth
For breaking/current news, start with **Google News** or a news aggregator first. Do NOT lead with The Verge, TechCrunch, Wired, or similar depth-focused outlets. These are great for background, not for what broke in the last 24 hours.

## Rule 2: Trust the user's currency signal
If the user tells you something is current or happened today, that overrides whatever stale article you just found. Do not argue with them. Pivot sources immediately.

## Rule 3: If one source fails twice, change strategy
Do not return to the same exhausted source (same domain, same search query variation). Move to a different source class after one failure.

## Rule 4: Confirm recency before reporting
Check publication timestamps. If the most recent article is days old and the user is asking about today, you have the wrong story.

## Rule 5: Prefer wire services for initial confirmation
BBC, Reuters, Politico, Axios, WaPo, The Hill, Semafor, The Economist, these move faster on breaking stories than trade pubs.

## Execution order:
1. `browser_navigate` → `news.google.com/search?q=<keywords>`
2. Scan top 5 results for timestamp (< 24h)
3. Click the most relevant recent result
4. If paywalled or blocked, move to next result
5. Cross-reference with one additional source before reporting

## What NOT to do:
- Do not lead with The Verge search for breaking news
- Do not give April reporting when user is asking about June
- Do not make the user argue to get you to search differently
- Do not say "I'll do better" without implementing the protocol
