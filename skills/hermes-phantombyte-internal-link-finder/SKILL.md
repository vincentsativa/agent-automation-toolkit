---
name: phantombyte-internal-link-finder
description: Use when linking PhantomByte articles. Finds best match.
category: content-swarm
---
# PhantomByte Internal Link Finder

## Trigger
Use when you need to find the most relevant PhantomByte article to link to for a given social media post or content description.

## Steps
1. **Extract key topics**: Identify core entities, technologies, or concepts from the post description (e.g., for "NVIDIA's Session-Cache Routing Cut Time to First Token 85 Percent", extract: NVIDIA, session cache, time to first token)
2. **Construct search query**: Format as `site:articles.phantom-byte.com [key terms]`
3. **Search**: Execute `web_search` with the query and `limit=10`
4. **Evaluate results**: Review each result's title and description for topical relevance to the post
5. **Select best match**: Choose the single article with strongest semantic overlap; if tied, prefer more specific/niche match over general
6. **Verify (optional)**: If relevance is uncertain, use `web_extract` on the top candidate to confirm content alignment
7. **Return output**: Output ONLY the article URL - no additional text, explanation, or formatting

## Pitfalls
- Never return multiple URLs; user requires exactly one link
- Avoid adding commentary; output must be pure URL per user's preference for concise, verified output
- Never offer external/non-PhantomByte articles as alternatives; the answer must be a PhantomByte internal URL
- Load this skill before answering any PhantomByte linking request; do not answer from generic web search first
- If no perfect match exists, return the most relevant result available (user prefers action over perfection)
- Prioritize topic-specific articles over general infrastructure/news pieces when applicable
- Match the article's thesis, not keywords. A liability or legal piece that mentions a product in passing is not a link for a post whose point is mandatory/unavoidable adoption of that product; pick the article whose core claim the post amplifies
- If the first pass returns only tangential results, run a second search with adjacent terms (jobs, raise, mandatory, search, policy) before selecting; if still no exact match, choose the article with the clearest thesis support for the post
- Trust the search relevance ordering but manually verify top 2-3 results for false positives

## Example
Input: "NVIDIA's Session-Cache Routing Cut Time to First Token 85 Percent"
Key terms: NVIDIA session cache time first token
Search: site:articles.phantom-byte.com NVIDIA session cache time first token
Best match: https://articles.phantom-byte.com/your-agents-kv-cache-dies-at-every-turn-boundary.html
Output: https://articles.phantom-byte.com/your-agents-kv-cache-dies-at-every-turn-boundary.html
