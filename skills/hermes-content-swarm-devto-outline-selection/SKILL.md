---
name: devto-outline-selection
description: Use when Vinny asks which outline to write next for dev.to.
version: 1.0.0
author: Karma
license: MIT
metadata:
  hermes:
    tags: [outline-selection, devto, keyword-gap, gsc, ga4]
    related_skills: [daily-outline-selection, google-search-console, google-analytics]
---

# Dev.to Outline Selection

Vinny drops two or three outlines and asks which one to write next for dev.to. The question is a keyword-capture question: which outline lands a query surface articles.phantom-byte.com does not have, on a domain that can rank for it. One pick, one reason, the numbers from this turn, done.

## When to Use

- Vinny attaches or references two or three article outlines and asks which one to write next for dev.to, or which dev.to article to publish first, or which outline captures keywords the site does not.
- Not for: a bare outline attachment with no question (not a request, wait); a site-side pick (load `daily-outline-selection`); writing or drafting the article.

## Pull the data first (four tool calls, no more)

Search Console property `https://articles.phantom-byte.com/`. dev.to has no Search Console property, so every number here is site-side signal for the same topics, and the reply says so in one line.

```bash
cd /c/Users/<USER>/AppData/Local/hermes/cache/scratch
GSC="C:/Users/<user>/AppData/Local/hermes/skills/content-swarm/google-search-console/scripts/gsc.py"
GA4="C:/Users/<user>/AppData/Local/hermes/skills/content-swarm/google-analytics/scripts/ga4.py"
OUT="C:/Users/<user>/AppData/Local/hermes/cache/scratch"
uv run --quiet --with google-auth --with requests python "$GSC" query --dimensions query --days 28 --limit 1000 --out "$OUT/gsc_q28.csv"
uv run --quiet --with google-auth --with requests python "$GSC" query --dimensions page --days 28 --limit 1000 --out "$OUT/gsc_p28.csv"
uv run --quiet --with google-auth --with requests python "$GSC" query --dimensions query --days 90 --limit 1000 --out "$OUT/gsc_q90.csv"
uv run --quiet --with google-auth --with requests python "$GSC" query --dimensions page --days 90 --limit 1000 --out "$OUT/gsc_p90.csv"
uv run --quiet --with google-auth --with requests python "$GA4" report --dimensions pagePath --metrics sessions,engagedSessions,engagementRate,averageSessionDuration --days 28 --limit 2000 --out "$OUT/ga4_p28.csv"
curl -sS --max-time 25 https://dev.to/feed/phantom-byte -o devto_feed.xml
grep -o '<title>[^<]*</title>' devto_feed.xml
curl -sS --max-time 40 https://articles.phantom-byte.com/sitemap.xml -o ph_sitemap.xml
grep -o '<loc>[^<]*</loc>' ph_sitemap.xml | wc -l
```

Pass absolute scratch paths: `$TMPDIR` in git-bash resolves to `/tmp`, outside the Hermes scratch dir, and the later parse pass will not find the files.

## Build the cluster table in Python, not by eye

Write one regex per outline from the source terms in its traceability block, plus the vocabulary the query would use (a reader searching for `trace act` types `download`, `registry`, `open weights`, `self-preferencing`). Filter both the 28-day and 90-day query rows and the page rows, and total impressions and clicks per cluster per window. Print the top rows with impressions, clicks and position.

- Report per cluster: query row count, impressions, clicks for 28d and 90d; page row count, impressions, clicks for 28d and 90d.
- Check the top cluster rows are actually the outline's topic. A regex on `nvidia` drags in Kumo and Pair hardware pages and inflates a policy cluster with chip traffic. Strip those and report the cluster as what it is. Do the stripping mechanically with an exclusion regex applied before the totals, not by eyeballing the top rows: `per watt|gpu|accelerator|tensor parallel|tokenizer|lpddr|spyre|hardware|contract analysis|rug|security architecture` for a cost or agent cluster. An unfiltered total can run 3x the real one and the reply's first sentence is already wrong.
- Print both the raw and the noise-stripped total for each cluster and quote the stripped one, so the inflation is visible and the numbers reconcile.
- Grep the same terms explicitly (`trace act`, `download`, `registry`, `open weight`, `enclave`, `self-preferenc`, `exfil`, `cyberstrike`, `prompt cach`, `deepseek`) and print the 28d and 90d impressions for each. Zero impressions on every term that names the piece is the strongest gap signal this skill produces, and it goes in the reply as a number.
- Look for the adjacent cluster that does rank. A policy outline can have zero on its named terms and still have a ranked foothold: confidential inference, sovereign stack, air-gapped questions at positions 5 to 8 with impressions. That ranked adjacency is the reason the piece can be written now instead of after the site earns the topic.
- Sitemap: count the URLs matching each cluster's vocabulary against the full `<loc>` list and print the count and the slugs. Eight policy-adjacent URLs where none mentions regulation or registries is the gap, measured.
- dev.to: list the 12 feed titles and name the closest existing post per outline, then one sentence on what the new piece must add to stay distinct. A hit is not a veto, but the reply names it.

## Decide on the capture gap

Rank the outlines on these, in order:

1. Zero-impression surface. Does the site have any 90-day footprint on the terms that name the outline's topic? The outline whose cluster the site does not surface for at all is the dev.to job, because dev.to can rank on its domain authority and the site cannot.
2. Ranked adjacency. Does the outline sit on a cluster the site already ranks at positions 5 to 12, so the new article lands next to an earning page instead of cold?
3. dev.to saturation. How many existing dev.to posts cover the same lane? Two or more in the lane means a third post reinforces a surface both domains already own. Name the two posts.
4. Measured demand is the counterweight, not the pick. A cluster with 5x the impressions on the site is a cluster the site already covers, so it loses the capture-gap test. Say that plainly and give its numbers so the read is visible. This is the reversal from the DEMAND-FIRST variant in `daily-outline-selection`, which applies when the ask names keyword demand or the site pick; when the ask names dev.to and the capture gap, the empty surface wins.
5. GA4 is the last tiebreak and usually does not reach it. Recompute the run medians this turn from the same pull (pages at 20 or more sessions; median engagement rate, median average session duration). A page under 20 sessions is `insufficient sample` and decides nothing. State that GA4 did not decide the call.

Tiebreak when both outlines read zero on their named terms (the common case, since neither title's coined phrases have any impressions): the dev.to lane count decides first, then the cluster the site already owns. The outline with 3 or more live dev.to posts in its lane loses to the one with none, even when its ranked adjacency is 2x bigger and its cluster is 2x wider. State the adjacency it loses in its own numbers so the read is visible. Never let the larger cluster win on size alone: a cluster the site already ranks on is the site's, not the second domain's.

## The reply shape

- Line one: `Pick: Outline #N, "full title."`
- The windows and the property, plus the one line that dev.to has no Search Console property.
- Keyword evidence for the pick: the zero-impression terms, the ranked adjacency with its numbers, the sitemap count.
- Why the other outline goes second, in its own numbers: cluster totals, sitemap URL count, dev.to posts in the lane, the GA4 floor result.
- Dev.to overlap to respect: the closest post and the one thing the new piece adds.
- Cost of the pick in one line: a news-pegged hook decays, the framework stays citable.
- Closing line: files written outside the answer, or none.

No decision file, no commit, no push for the dev.to variant. The CSVs in scratch are the only files written.

## Pitfalls

- Answering with a menu of trade-offs. One pick, one order, the numbers.
- Quoting a cluster total that includes hardware or vendor rows that the regex dragged in. Print the top rows and check them.
- Treating `zero impressions` as `zero demand` and flipping to the loud cluster. Zero impressions means the site cannot see the demand, which is exactly why dev.to is the channel for it; the ranked adjacency is the evidence that the topic converts for this site.
- Skipping the dev.to feed check. A lane the dev.to archive already covers twice is the reason the bigger cluster loses.
- Sizing the cluster off the 28-day window alone. Pull both, report each with its window, and let the 28-day row decide which terms are rising.
- Hard-wrapping the reply or the skill text.
