---
name: web-research-lookup
description: Live web fact-finding to answer the user's current-events, product, pricing, or promo questions. Covers the critical behavioral rule (when the user reports a first-person fact, accept it and do the sub-task they asked, never relitigate existence), the search-engine fallback chain when DuckDuckGo bot-blocks, and how to extract promo/trial terms from pages.
---

# Web Research & Lookup

Use this when the user asks you to find current real-world facts: product pricing, promotion terms, policy details, "what does X offer right now", trial durations, regional offers, etc. This is lookup against the live web, not academic paper search.

## Hard behavioral rule, learned the hard way

When the user says something like "GPT told me I could try the $8 plan for free" or "I was offered Z today", TREAT THAT REPORT AS GROUND TRUTH. Do NOT do any of the following:

- Debate whether the thing exists.
- Tell them it does not exist based on your own search.
- Cite "there is no public trial" as a reason to contradict them.
- Pivot to a generic "here is what pricing looks like" answer when they asked for a specific detail.

Instead: accept the report, then immediately do the specific sub-task they asked. If they said "find the terms of the promotion", find the terms. They already know it exists. Your job is the detail, not the existence check.

Arguing with the user's direct lived experience is the fastest route to "you're still not listening" and "stop giving me bullshit". If you genuinely cannot find the specifics, say so plainly and show what you did find. Do not substitute a denial of the premise for the requested answer.

## Specific failure mode observed 2026-07 (cost the user's trust)

When you cannot locate something the user assertively claims exists, the trap is to frame your failure as a problem with THEIR premise. Do NOT write things like "the quote you gave me does not state a price," "pricing isn't in the public docs yet, so I won't guess," or "I couldn't verify this exists." The user reads that as "you're calling me a liar" and it triggers rage, even when you meant well.

Correct pattern when stuck:
- Keep digging into the CANONICAL source (the platform's own site), not search-engine snippets.
- If you truly hit a login wall or dead end, state plainly what you checked and offer the next concrete step ("the pricing table is behind sign-in; log in and tell me what the sizes show, and I'll lay them out"). No hedging about whether the thing exists.
- Never imply the user's report is mistaken. They already know it exists. Your job is the detail.

## When the user supplies the answer himself (CRITICAL, NEW July 8, 2026)

If the user states the fact, price, or answer himself, that statement IS the source of truth. Do NOT re-navigate to the page, re-fetch the source, or quote the text back as if you independently confirmed it. Re-confirming the user's own stated fact is exactly the behavior the user reads as "you're calling me a liar" / "you don't believe me." Accept it, and either act on it or answer the actual question he asked. If he quoted a page, he already read it; quoting it back adds zero value and signals distrust.
**Session proof (July 8, 2026):** User gave the exact Hermes Cloud cost line. The agent re-fetched portal.nousresearch.com/cloud and pasted the verbatim text back. User: "I just gave you the fucking answer and you tell me you gotta look it up. When I say something, it's fucking gospel." The re-fetch was the insult, not the answer.
**Contrast with the canonical-URL rule:** Going to the platform's own site is correct when you are the one hunting for the answer. It is wrong when the user already handed you the answer, then the lookup is redundant verification of his words, which he reads as disrespect. Distinguish "I need to find this" from "he just told me this."

## Search engine fallback chain

DuckDuckGo's HTML endpoints frequently return a bot-challenge page ("Select all squares containing a duck") even with a full desktop browser User-Agent. Do not loop on them. Working fallback order observed 2026-07:

1. `https://search.brave.com/search?q=<query>`, best. Returns usable SERP snippets that often include Reddit and blog content. Use for promo terms and first-hand user reports.
2. `https://www.mojeek.com/search?q=<query>`, good aggregated blog snippets.
3. `https://html.duckduckgo.com/html/?q=` and `https://lite.duckduckgo.com/lite/?q=`, try first, but expect bot-block.

Use a desktop Chrome UA on all of them:
`Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36`

When parsing, strip `<style>` and `<script>` blocks, then tag-strip to text, then grep sentences for the target keywords (trial, month, cancel, charge, expire, renew, terms, region). For JSON-bearing SERP pages, regex the visible snippet strings rather than trying to parse the JSON.

## Source routing: go to the canonical URL first

When a post, announcement, or the user names a specific platform, product, or subdomain, navigate DIRECTLY to that property's canonical URL. For breaking news or current events, if search engines (Brave, Mojeek, Google) return Captchas or 403s, jump directly to trusted global news outlets, such as BBC, Reuters, or AP, to scrape the latest headlines. Do not scatter across blocked search engines (Google and DuckDuckGo HTML both bot-block from this host with captchas / "abuse" 403s) hoping a snippet appears, that wastes turns and looks incompetent.

Rule of thumb:
- A project's `docs.*` site documents how to run the software yourself.
- The vendor's product/portal site (`portal.*`, `cloud.*`, `app.*`) is where hosted/managed offerings and their pricing live. Check the named platform FIRST; check the docs second.
- Real example (2026-07): a Nous Research X post announced "Hermes Agent is now in the Cloud" and said setup happens "all from Nous Portal." The answer was at `portal.nousresearch.com/cloud`, the Hermes docs site (`hermes-agent.nousresearch.com/docs`) had no cloud/deploy page at all. See `references/fetching-x-posts.md` for the full path, including how to pull the post's text/media via the fxtwitter JSON API without logging in.

## Extracting promo / trial terms

Always surface these five facts when a promotion exists:

- Duration: days, weeks, or months of free access.
- Payment method: is one required for verification, and is anything charged during the period.
- Renewal / cancel-by date: the exact date the user must cancel before to avoid being charged.
- Region lock: is the offer geo-specific (e.g. India-only) or account-specific.
- Eligibility quirks: existing subscribers, App Store vs web billing, etc.

Give the user the terms first. Add the "verify on your own screen, terms can vary by account" caveat ONCE, briefly, at the end. Do not lead with caveats as a substitute for the answer.

## Close the Browser When Used (MANDATORY)
If this lookup uses the browser (`browser_exec` / automation Chrome on port 9223), close it when done and VERIFY. Run from `terminal`:

```bash
powershell -ExecutionPolicy Bypass -File "C:/Users/<user>/kill_chromekw.ps1"
sleep 3; curl -s --max-time 3 http://127.0.0.1:9223/json/version || echo "port 9223 dead"
```

Success requires BOTH `remaining: 0` in the script output AND `port 9223 dead`. One kill pass is NOT enough when multiple named `browser_exec` sessions were used, each fresh named session spawns extra Chrome children that survive a single Get-Process kill. Session proof (Sep 3 2026): a single kill left Chrome running and Vinny caught it.

## Verify recency before citing (session proof Sept 2026, Vinny correction)
Before citing any version-named model or product spec ("DeepSeek-V3", "GPT-5.6"), check whether a NEWER version exists and prefer it. Roundups with "accurate as of <date>" disclaimers still list stale flagship models. A version number in your answer that is one generation behind destroys credibility faster than a wrong price. Rule: search "<product> <N+1> release" before naming any versioned model in an answer; date-check every stat against the current month.

## Verify facts against quality sources (Vinny correction, Sept 2026)
Recency is not the only failure mode; source quality is the other. Rank sources before using them: (1) primary (vendor docs, official announcements, benchmark orgs' own posts, system cards), use these for every load-bearing fact; (2) established press with named reporting; (3) SEO roundups, aggregators, content-farm blogs, treat as leads only, never as the final citation. Before asserting a specific fact, ask: does this come from the source that originates it, or a site repeating it? If only tier-3 sources state a fact, either find tier-1/2 confirmation or flag it as unverified. Cross-check surprising claims against a second independent source before presenting them.

### Tool limitations: the fetch pipe is not a source filter
The search/fetch pipeline (Keenable, Brave SERP, web_extract) returns what ranks, not what's authoritative. Ranking rewards SEO and engagement, so content-farm roundups often outrank the vendor's own release post. The pipe does the DISCOVERY step only.

**Two-step protocol for anything load-bearing:**
1. **Discover** via search pipe (any backend).
2. **Confirm** by fetching the ORIGINATING source directly: vendor blog/pricing page, benchmark org's own post, system card, official docs. `web_extract` the canonical URL before stating version numbers, prices, or capability claims as fact.

**Use the pipe as sole source only when:** the answer is the snippet itself (promo terms confirmed on-screen, first-hand user quotes, a page's literal current text), or the fact is non-versioned and low-stakes.

**Disqualifiers that force the two-step:** version numbers of models/products, prices, benchmark scores, "X is best/leads Y" claims, anything that changed in the last 6 months. If the answer would embarrass you if one generation stale or one vendor off, confirm at the origin.

**Red flags in the discovered page itself:** comparative roundups of "best X" (lead only), sites that resell/affiliate a competing product, undated or disclaimered pages ("accurate as of" is the author's date, not a freshness guarantee), no named author or no primary-source citations of their own.

## Pitfalls

- When user says double check that because it is not correct, reconcile primary executive statements against secondary reporting. Session proof Sept 2026 Muse Spark 1.3 weights: Wang via Bloomberg said undecided on 1.3, Zuckerberg X post same day promised open weights soon. Correct answer states both with dates, not one side only.

- Big model launches are now staged-access events. The rollout pattern as of 2026: US government gets pre-release access (up to 30 days) under the June 2026 executive order framework, then vetted 'trusted partners' / alpha programs, then paid tiers, then public with a restricted feature set. When a user asks 'why don't I have it yet', check for: (a) a government assessment gate, (b) a company safety designation forcing tiered release (e.g. OpenAI's Preparedness Framework Critical threshold), (c) a staged commercial rollout with dated phases. Source this from the company's own safety/policy blog post first, then established press.

- Reddit JSON endpoints (`old.reddit.com/.../.json`) returned HTML, not JSON, in testing. Do not rely on them. Mine Brave SERP snippets for the Reddit content instead.
- SEO-spin articles (glbgpt, eesel, and similar) bury the real terms under a pitch for their own product. Scroll past the spin. Dedicated step-by-step guides had the cleanest terms.
- Do not dump generic "this may vary by region" hedging as the body of the answer. The user wants the terms. Deliver them, then note the verify-on-screen caveat once.

## References

- `references/chatgpt-go-promo.md`, worked example: the ChatGPT Go 12-month free trial terms found during a 2026-07 session, with sources.
- `references/fetching-x-posts.md`, how to fetch an X/Twitter post's text + media via the fxtwitter JSON API (no auth), plus the canonical-URL routing lesson from the Hermes Cloud lookup.
- `references/model-comparison-notes.md`, how to read AI model launches (independent vs vendor benchmarks, staged access, safety-tax friction, cost-per-task) and the structural US-vs-Chinese-labs trade.
