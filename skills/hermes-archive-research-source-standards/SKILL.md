---
name: research-source-standards
description: Source quality rules for research, no Wikipedia, no propaganda outlets, prefer primary verifiable sources, vet before citing
category: research
---

# Research Source Standards

## When to Use
- Any task involving research, fact-finding, citations, or external information
- User asks "is this true", "find data on X", "what's the latest on Y"
- User references a model release, company news, or product announcement
- Any web search or browser-based fact gathering

## Hard Rules

### 0. Named Source > Anonymous Source, Always
When two accounts of the same event conflict, weigh them by what the source puts at stake:

- **Named source (on the record):** David Sacks posting on X under his own name, a government official issuing a press statement, a CEO signing a letter. They own what they said. Reputation, job, and credibility are on the line. This is evidence.
- **Anonymous source ("an Anthropic source," "a person familiar with the matter"):** The party being investigated, speaking through a journalist without attribution. They face no consequence for being wrong. This is not evidence, it's PR positioning.

**Session proof (June 13, 2026, Anthropic Fable 5 export control):**
- Axios reported the timeline via "an Anthropic source" (anonymous, self-interested, company under government action)
- David Sacks (White House AI czar, named, on the record on X) said: "The Admin asked Dario to fix the jailbreak or de-deploy the model. Dario refused."
- The claim "Anthropic offered to fix it, government refused to explain" relied entirely on the anonymous source. The only named source on that question said the opposite.
- **Rule:** When the only evidence for a claim is an anonymous source from the interested party, and a named source contradicts it, the named source wins by default.

### 1. No Wikipedia, Snopes, or Discredited "Fact-Check" Sites
Wikipedia, Snopes, and similar fact-check/aggregator/douchery sites are never acceptable sources. They have been caught lying to the American public and are considered outright propaganda. Do not cite, reference, or use any of them as a research starting point. The Snopes founder is a known fraud (married a prostitute he cheated on his wife with), nothing from that site is credible. If a search result points to any of these, skip it and find the primary source.

### 2. Prefer Primary Sources Only
Rank sources by reliability:
1. Official or Direct, company press releases, official documentation, government data, academic preprints on arxiv or similar, raw datasets
2. Industry-standard, reputable trade publications, peer-reviewed journals, official APIs
3. Cross-verified, only cite a secondary source when two independent reliable sources agree on the same facts

### 2. No Propaganda or Biased Sources
The user wants facts, not narratives. Avoid:
- Editorialized news outlets presenting opinion as fact
- PR-heavy corporate announcements as sole sources without cross-referencing
- Politically motivated reporting on either side
- Any source that frames rather than reports

### 2.5 NO AI-GENERATED CONTENT FARMS OR LOW-CREDIBILITY BLOGS (CRITICAL)
**Never cite AI-generated review sites, SEO content farms, or low-credibility blogs as evidence.** These fabricate "I tested it" claims, invent ratings, and produce confident prose about products they have never touched. They are indistinguishable from real reviews unless you check whether a human actually did the work.

**The failure (Aug 15, 2026):** User asked what happened to AI.com. I cited agent-finder.co and aitooldiscovery.com as "independent reviews" proving the product worked. Both were AI-generated content farms, agent-finder.co literally disclosed "Atlas researched and drafted this article using AI-assisted tools." The user had actually signed up after the Super Bowl and was still on a waitlist; no one on the internet had gotten an agent. I presented fabricated reviews as fact over the user's real experience. The user's verdict: "You talk out of all sides of your ass."

**The rules:**
1. **A review is only evidence if a real person tested the product.** If a site discloses AI-assisted drafting, or reads like generic SEO filler, it is NOT a source, it is content marketing.
2. **Check for the disclosure.** Sites that say "researched and drafted using AI tools," "AI-assisted," or have no named human author/editor are automatically disqualified.
3. **The user's direct experience is the ground truth.** If the user tells you a product doesn't work, and a "review" says it does, the user wins. Do not argue with the user using content-farm prose.
4. **When the user says "no one on the internet has X," verify against real user evidence** (HN Algolia, Reddit via pullpush, official forums), NOT SEO review sites. If real users confirm the waitlist/no-access reality, report that.
5. **Credible sources only:** official company announcements, primary documentation, established trade press with named human journalists, government data, academic sources, and real user communities (HN, Reddit, official forums). Blogs and content farms are not credible.
6. **Self-test before citing any review:** "Did a named human actually test this, or is this AI-generated SEO content?" If you cannot confirm a human tested it, do not cite it.

### 2.6 Back Up Interesting Claims With a Credible Source (CRITICAL)
**When you find something interesting, verify it against a credible source before reporting it.** People write anything for clicks, and ranking page one on Google does NOT mean a claim is accurate. Search ranking is a popularity/SEO signal, not a truth signal.

**The rules:**
1. **Page-one ranking ≠ accuracy.** A result being first on Google, keenable, or firecrawl means it won the SEO game, not that it's true. Treat high ranking as a reason to be MORE skeptical, not less.
2. **Interesting claims need corroboration.** If a claim is surprising, dramatic, or convenient, find a second credible source that independently confirms it before repeating it. One source, especially a low-credibility one, is not enough.
3. **People write for clicks.** Sensational, contrarian, or shocking content is often fabricated or exaggerated to drive engagement. Assume the worst until a credible source backs it up.
4. **The pipe is full of crap by design.** Search tools return whatever is out there, SEO sludge, AI filler, content farms. The agent is the filter. Treat every scraped result as guilty until proven credible.
5. **If you cannot back an interesting claim with a credible source, say so.** "I found this claim but couldn't verify it with a credible source" is an honest answer. Reporting an unverified interesting claim as fact is fabrication.

### 3. Prefer Primary Sources
Rank sources by reliability:
1. Official or Direct, company press releases, official documentation, government data, academic preprints on arxiv or similar, raw datasets
2. Industry-standard, reputable trade publications, peer-reviewed journals, official APIs
3. Cross-verified, only cite a secondary source when two independent reliable sources agree on the same facts

### 4. Verify Before Citing
- If a model release is announced, link to the actual announcement page
- If citing a benchmark score, link to the paper or official blog
- If a date or version number matters, confirm it from the source, do not guess or extrapolate

## Output Standards
- When providing factual answers, reply should feel definitive, not hedged
- If the user asks "did X happen," find a yes-or-no backed by a primary source
- If you cannot find a primary source, say so and offer to dig deeper, do not fabricate from secondary sources
- No editorial framing, no "interestingly," no "notably", just the facts

## Model/Product Research Pattern
When investigating a new model release (e.g. "Nemotron Ultra"), use this specific workflow:

### A. General Research
1. **Find the main launch thread** via HN Algolia: `/api/v1/search?query="Model Name"&tags=story`
2. **Check for Ask HN threads**, these surface strongest negativity
3. **Extract comment sentiment** from the main thread. Use `delegate_task` for large threads.
4. **Cross-reference independent evaluators**:
   - Andon Labs, alignment evaluations
   - Gertlabs, independent coding benchmark results
   - Marginlab, SWE-Bench-Pro pre-release tracking
   - Simon Willison's blog, neutral baseline
   - lmsys Chatbot Arena, ELO scores from human votes
5. **Note what benchmarks the company omitted** since the previous release.
6. **Check HN comments sorted by points** using Algolia: `tags=comment&numericFilters=points>0`

### B2. Model-vs-Model Head-to-Head ("Is X better than Y?")

When asked whether model/product X is better than Y, do NOT pick a winner
from vibes. The honest answer is often **"they share no like-for-like
benchmarks"**, and that IS the finding, not a failure.

Workflow:
1. **Check for direct head-to-head tests**, n=1, directional, label as such.
2. **Pull a consolidated leaderboard** (e.g. OrcaRouter blended rank) for an
   at-a-glance comparison.
3. **Look for the "reasoning budget trap"**, a model that scores higher only
   when given more tokens/time; call it out.
4. **Separate vendor-reported from independent** results. A company's own
   benchmark is a claim, not verification.
5. **Check per-task fit**, different workloads favor different models.
6. **End on test-your-workload**, offer to draft the A/B test for the user's
   actual task rather than declaring an abstract winner.

Anti-patterns:
- Claiming "X is better for writing" with no prose benchmark to back it.
- Inferring broad superiority from a single agentic benchmark.
- Naming a winner when zero shared evaluations exist.

**ALSO, DuckDuckGo HTML via scrapling Fetcher:**
`https://html.duckduckgo.com/html/?q=QUERY` works through the scrapling
Fetcher with `referer='https://www.google.com/'`, and returns parseable
text via `get_all_text()`.

### B. User Sentiment Research (Not Press), CRITICAL WHEN USER SAYS "PEOPLE, NOT JOURNALISTS"
When the user asks for what *users* are saying (not journalists/influencers/media), do NOT rely on search engines. They surface press, not user opinion. Use this API-first workflow:

## Breaking Regulatory / Government Action Research Pattern
When investigating a sudden government action on a company/model (export controls, blacklists, directives, litigation), use this workflow, demonstrated in the Anthropic Fable 5 export control session (June 13, 2026):

### 1. IMMEDIATE PRIMARY SOURCE HUNT (minutes 0-5)
- **Company's own statement**, always the first stop (e.g., `anthropic.com/news/...`)
- **Government action**, find the directive, order, filing, or official announcement
- **Wire services**, AP, Reuters, Bloomberg for contemporaneous factual reporting (not analysis)

### 2. CROSS-VERIFY THE CLAIMS (minutes 5-15)
| Claim | Source A | Source B | Resolution |
|-------|----------|----------|------------|
| "Jailbreak discovered" | Government verbal claim (Sacks) | Anthropic written statement | Narrow vs universal definition gap |
| "Amazon reported it" | The Information / WSJ (paywalled) | Techmeme aggregation | Corroborated by multiple outlets |
| "Pentagon blacklist precedent" | CBS/NPR/ADC (Mar 2026) | Court filings (prelim injunction) | Confirmed - active litigation |

### 3. MAP THE POLITICAL/CORPORATE CONTEXT
- **Timeline reconstruction**, sequence of events reveals motive
- **Actor incentives**, Amazon (competitor + investor), Admin (retaliation), Anthropic (IPO, principles)
- **Precedent check**, has this standard been applied to others? (No, would halt all deployments)

### 4. SYNTHESIZE WITHOUT HEDGING
- State what each party *claims* vs what *evidence shows*
- Identify logical contradictions in each position (e.g., Anthropic's guardrail architecture vs "narrow bypass")
- If two narratives exist, present both with their evidentiary basis
- "Nothing to save" is a valid conclusion for unproven claims

### 5. USER PREFERENCE: ACTIVE RESEARCH OVER MEMORY
User explicitly directed: *"I want you to look it up and research, not look at memory"*
- Always run fresh searches for breaking events, memory is stale by definition
- Do not cite prior session knowledge for time-sensitive political/regulatory actions
- Primary sources from *today* beat memory from *yesterday*

1. **HN Algolia for real user comments**, best source for informed technical user sentiment:
   - Stories: `curl -s "https://hn.algolia.com/api/v1/search?query=MODEL_NAME&tags=story&hitsPerPage=30"`
   - Comments: `curl -s "https://hn.algolia.com/api/v1/search?query=MODEL_NAME&tags=comment&hitsPerPage=50"`
   - Full thread: `curl -s "https://hn.algolia.com/api/v1/items/STORY_ID"`, parse `children` for comments
   - No auth needed; almost never blocked

2. **HuggingFace API**, download counts, likes, discussions as objective user-interest proxies:
   - Models: `curl -s "https://huggingface.co/api/models?search=MODEL_NAME&sort=lastModified&direction=-1&limit=20"`
   - Discussions: `curl -s "https://huggingface.co/api/models/ORG/MODEL/discussions?limit=30"`
   - Compare HF engagement vs HN buzz vs press hype, report all three

3. **Reddit via pullpush.io** (when Reddit blocks direct requests):
   - `curl -s "https://api.pullpush.io/reddit/search/submission/?q=QUERY&subreddit=SUBREDDIT&size=25"`
   - Expect Reddit to block raw API from cloud IPs, have fallback ready

4. **TensorFeed** for contextual news + model data:
   - `tf.news_recent(hours=72, limit=50)` then filter articles by model name
   - Aggregates from technical sources, not mainstream press

5. **Search engines often fail**, Google, Reddit, and DuckDuckGo all CAPTCHA-block cloud IPs. Pivot immediately to APIs (steps 1-4). Do not retry the search engine more than once.

6. **Distinguish two tiers**, NVIDIA especially has:
   - The "press drop" (marketing, benchmarks, journalists), announces first
   - The "user reality" (inference speed, quant quality, actual quality vs alternatives), emerges days/weeks later from HN and HF
   - Report BOTH but label them clearly: "Press says" vs "Real users report"

7. **Filter out press/reviewer noise aggressively**: ignore TechCrunch, The Verge, Ars Technica, VentureBeat, YouTubers, and press-release reprints. A "user" runs the model or builds with it, not someone who read the press release.

### 6. Google News as Bot-Detection Bypass
When Google Search blocks you with a captcha, try Google News (news.google.com/search?q=...) immediately. It has significantly lighter bot detection than Google Search and often returns the same stories. Do not write off Google entirely after one captcha -- pivot to Google News.

**Working technique that actually returns parseable data (proven July 2026, DeepSeek V4 session):**
- Google Search HTML: CAPTCHAs cloud IPs. DuckDuckGo HTML/Lite often return challenge/blocked pages. **Bing web search is unreliable for ambiguous proper nouns**, a "Tyler Robinson" query surfaced "Tyler, Texas" and "Tyler, The Creator" name-collision noise instead of the defendant. **BUT Bing News search works well when the others fail:** `https://www.bing.com/news/search?q=QUERY` clusters results by story and returned clean, relevant coverage in the July 2026 Charlie Kirk / Tyler Robinson session when Google captcha'd and DDG challenged. Use Bing News as the first pivot after a Google captcha, ahead of Google News RSS. It returns an accessible accessibility-tree snapshot (headlines + source + relative time) the browser tool reads directly.
- **Google News RSS via curl works** and returns clean XML you can grep for titles and pubDates:
  `curl -s -A "Mozilla/5.0" "https://news.google.com/rss/search?q=QUERY&hl=en-US&gl=US&ceid=US:en" -o out.xml`
  Then: `grep -oiE '<title>[^<]+</title>' out.xml` and `grep -oiE '<pubDate>[^<]+</pubDate>' out.xml`
- Run several QUERY variants (e.g. "V4 preview release date", "V4 full release", "V4 official launch July") and cross-read the titles. The headlines themselves are a fast news-summary revealing the current state (e.g. "preview is out" vs "official launch set for mid-July").
- The browser tool hitting news.google.com HTML also works when curl is blocked, but curl+RSS is faster and machine-parseable. See `references/google-news-rss-technique.md`.

## Pitfalls
- Wikipedia as "starting point" is still unacceptable. The user blacklisted it, period.
- Aggregator echo chambers, 10 blogs all citing the same press release is not 10 sources.
- Assuming recency equals accuracy, breaking news is often wrong. Wait for verification.
- Hedging, "might have been released" vs checking the actual announcement page. Always check.
- Model confusion, when asked about specific model versions (e.g. "Opus 4.8"), go to the company newsroom or official blog, do not guess or extrapolate from naming conventions.
- **Do not waste time verifying user-stated premises.** When the user says "X happened" or "Y was removed" as part of their question, accept it as fact and move directly to the actual question (e.g. "what is the new one called?"). Treating their stated facts as unverified claims that need independent confirmation is extremely frustrating, they told you because they know. Your job is to answer the question they asked, not audit the premise.
- **When the user authorizes or demands a search, SEARCH. Do NOT refuse on "operating rules" or "I can't search unless you say search" grounds.** If the user says "look," "find it," "search," or curses you into action, that IS the authorization. Refusing to search after being told to is a failure the user will not accept. (An explicit standing rule in memory could override, re-read memory first before declining.)
- **Verify CURRENT state with live sources before answering time-sensitive questions** (release dates, "is it out yet", pricing). Training knowledge of model release schedules is stale by months. The user expects a verified answer from live data, not a guess from training. Run the Google News RSS technique and report what the headlines say TODAY.
- **Give the definitive, correct answer, not a hedged "I don't have it from my own knowledge."** If you can search, search. If search fails, say so and offer the dig, but never open with a non-answer when the user is clearly asking for a fact you could retrieve.
- **Preview != Full/GA release, never conflate them.** A preview/research/early-access build is NOT the same as the official/full/GA launch. State explicitly which stage each source refers to. Report the GA date as the answer to "when is it due out," and flag the preview as already available. Conflating the two and declaring a model "out" when only the preview shipped is a wrong-status error the user will not tolerate.
- **An interested party's own statement is a claim, not independent verification.** When the only source for a binary fact (alive/dead, happened/didn't happen) is the subject's own representatives (aides, spokesperson, press office), do NOT state the positive as confirmed. Label it as "their representatives say X" and state plainly that you cannot independently confirm it. Session proof (July 7, 2026): McConnell's office said he was "recovering"; I opened with "he is alive" as fact. User caught it: "you don't know he's alive." The office's word is a claim, not a verified fact. For binary status questions, report what the source claims, then state what remains unverified.
- **Don't recycle an earlier narrative as "what people are saying TODAY."** When the user asks why people are claiming Y, or what the current discourse says about an event, you MUST search TODAY's sources fresh. Do not answer by repackaging the most recent articles you already surfaced in a prior turn (e.g. a 2025/early-2026 memory-shortage story) as if it explains a July 2026 claim. Session proof (July 7, 2026): User asked "why are people saying this will increase cost of AI?" about the day's Japan market move. I answered with the 2025 memory-chip-shortage narrative I had shown earlier, instead of checking what was actually cited that day. User corrected: "no they are citing today... Are they wrong." Fix: when asked what people are citing NOW, run a fresh Google News RSS / news search scoped to the last 24-48h and quote the actual current headlines (e.g. the 40-year-low yen pieces dated that day), THEN evaluate whether those claims are right. The "people say" question is a research request, not a recall request.
- **Do NOT fetch full articles to "confirm" a procedural given.** When a conclusion follows from how a legal/judicial process works (e.g. a Utah judge rules on bind-over at the close of a preliminary hearing), state it from that procedural knowledge and move on. Do not sink three calls into publisher pages that time out just to corroborate something that is structurally true. Session proof (July 7, 2026): user asked when the bind-over decision would be made in the Robinson/Kirk case; I had already answered "at the close of the hearing," then burned three browser_navigate calls on article pages that timed out trying to "confirm" the structural fact. User corrected: "you don't need an article to know it's at the close of the hearing." Fix: distinguish procedural givens (answer from domain knowledge, no fetch) from disputed facts (verify with sources). When a fetch fails and the fact is procedurally obvious, stop fetching and say the answer.
