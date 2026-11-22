---
name: rss-research
description: RSS-first research workflow. Fetch feeds with rss-fetch.py before falling back to browser. Save feeds for repeat sources.
version: 1.0.0
---

# RSS Research Workflow

## Hard Rule

Before any `browser_navigate` or `web_search` for research, ALWAYS check for an RSS/Atom feed first. Only fall back to browser if no feed exists or the feed is stale/empty.

## Tool

`rss-fetch.py` lives at `~/bin/rss-fetch.py`. On Windows (git-bash), use:

```bash
python "$(cygpath -w ~/bin/rss-fetch.py)" <args>
```

## Commands

### Fetch a feed
```bash
python "$(cygpath -w ~/bin/rss-fetch.py)" "https://example.com/feed/" --limit 10
```

### Filter by recency
```bash
python "$(cygpath -w ~/bin/rss-fetch.py)" "https://example.com/feed/" --days 1
```

### Search within feed
```bash
python "$(cygpath -w ~/bin/rss-fetch.py)" "https://example.com/feed/" --search "keyword"
```

### Save a feed for repeat use
```bash
python "$(cygpath -w ~/bin/rss-fetch.py)" --add-name "Source Name" "https://example.com/feed/"
```

### List saved feeds
```bash
python "$(cygpath -w ~/bin/rss-fetch.py)" --list
```

### Scan all saved feeds
```bash
python "$(cygpath -w ~/bin/rss-fetch.py)" --scan
```

## Feed Discovery

When researching a site, try these common feed URLs:
- `https://site.com/feed/`
- `https://site.com/feed.xml`
- `https://site.com/rss/`
- `https://site.com/rss.xml`
- `https://site.com/atom.xml`
- `https://site.com/index.xml`
- `https://site.com/category/ai/feed/` (WordPress pattern)

## Known Working Feeds

| Source | RSS URL |
|--------|---------|
| TechCrunch AI | `https://techcrunch.com/category/artificial-intelligence/feed/` |
| The Verge AI | `https://www.theverge.com/rss/ai-artificial-intelligence/index.xml` |
| Ars Technica AI | `https://arstechnica.com/ai/feed/` |
| Hugging Face | `https://huggingface.co/blog/feed.xml` |
| Google AI | `https://blog.google/rss/` |
| NVIDIA AI | `https://blogs.nvidia.com/feed/` |
| Wired Ideas | `https://www.wired.com/feed/category/ideas/latest/rss` |
| Ben's Bites | `https://www.bensbites.com/feed` |
| MIT Tech Review AI | `https://www.technologyreview.com/topic/artificial-intelligence/feed/` |
| The Decoder | `https://the-decoder.com/feed/` |
| MarkTechPost | `https://www.marktechpost.com/feed/` |

## Sites Without RSS (skip these, use browser as last resort)

Anthropic, OpenAI, DeepMind, a16z, VentureBeat AI, Stability AI, Lambda Labs, AI Magazine, TLDR AI.

## Guiding Principle

Sites without RSS feeds are generally not worth reading. No RSS means they want you in their walled garden with tracking, JS bloat, and ad impressions, not reading on your terms. Don't waste time trying to scrape them. If a source doesn't expose a feed, move on.

## Output

All commands return clean JSON with: title, link, description, pub_date, source, guid. Pipe through `python -m json.tool` or parse inline.
