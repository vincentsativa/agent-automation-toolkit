# Adding a Source to the Job Search Pipeline

A board earns a place in `config/sources.json` by passing a probe first, and an adapter earns trust by filling the same normalized contract as every other source.

## Probe before you register

One call per candidate, and read the shape of what comes back rather than only the status code:

```python
import urllib.request
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126.0 Safari/537.36"}
req = urllib.request.Request(url, headers=UA)
r = urllib.request.urlopen(req, timeout=20)
body = r.read(80_000).decode("utf-8", "replace")
print(r.status, r.headers.get("Content-Type"), len(body))
print("items:", body.count("<item"), "| looks like json:", body.lstrip()[:1] in "[{")
print(body[:120].replace("\n", " "))
```

How to read it:

- JSON array, or an object with a jobs, items or data key: adapter target.
- RSS or Atom with `<item>` entries: adapter target, and check the item fields for an `expires_at` or `validThrough`, which is free liveness evidence no other source gives you.
- A 200 response whose body is HTML where a feed used to be: the board retired the feed. Do not register it.
- A feed that parses cleanly but returns zero items: no listing volume, however healthy the URL looks. Re-probe a day later before deciding, because some gig boards sit in this state permanently.
- 403, 404, 410, or a redirect that lands on the homepage: not usable from a script.
- An XML body under about two kilobytes: an empty shell.

## Shapes that look like success and are not

- Items whose dates are months old while the endpoint answers happily. Check the pubDate of the first few items, never the status code alone.
- Filter parameters that are silently ignored, so every query returns the same rows. A pool that looks broad is worse than a small honest one, because the run then reports coverage it does not have.
- A search endpoint with a hard row cap and no pagination. Treat it as low volume no matter what its documentation claims, and do not spend run time widening the terms for it.
- Pagination that does work, through an `offset`, `page` or `cursor` field. That is the cheapest volume in the whole pipeline: twenty rows a page across ten pages is two hundred candidates in seconds.

## The adapter contract

Every adapter returns a list of normalized records. Fill these fields and let the shared helpers derive the rest:

- `source`, `source_id`, `title`, `company`, `url`
- `posted` in any parseable form. `age_days` is derived from it, and staleness is the filter that removes the most leads, so a missing date weakens the whole run.
- `location` verbatim, because the US eligibility gate reads that field and nothing else.
- `employment_type` verbatim, because both the background-check tier and the hours assumption read it.
- `pay_raw` when the board states pay; leave it empty otherwise and let the page scan try.
- `description` as the board's own markup or text, capped. The pay parser, the apply-target extractor and the blocked-phrase screen all read that field.
- `extra` for board-specific fields worth keeping, such as `expires_at`.

`record()` in `collect.py` derives `age_days`, `pay`, `hours_per_week`, `apply_url` and `apply_email`. Do not set those in an adapter, or two sources end up disagreeing about the same lead.

## Pay phrasings per board

The parser knows these shapes. A board that words pay differently gets the parser taught the new shape rather than a looser fallback regex, because a loose regex turns revenue figures into salaries:

- Jobicy job pages print an annual line as dollars followed by the words market range and per year.
- RemoteOK carries a `salary` string on some rows and `salary_min` plus `salary_max` on others.
- Himalayas splits pay into `minSalary`, `maxSalary`, `salaryPeriod` and `currency`, which is the cleanest pay data of any source in the registry.
- HN Who is hiring headers are pipe-delimited, and the range often lands in the fourth field as a monthly figure, an hourly rate, equity language, or an OTE figure.
- Per-task, per-article and per-video work is priced per unit, so the unit word is the period: task, article, piece, video, post, deliverable. A currency-prefixed amount like US$1,000 is only readable once that trailing unit is captured.

## Freshness and geo traps per source

- Monthly HN threads: the thread date is not the posting date. Use each comment's own timestamp, or older comments ride into the report as fresh.
- Boards that re-date an old posting: when the board date and the employer page date disagree, the employer page wins.
- Boards carrying both a region and a country field: the country field is the one that decides US eligibility.
- A location of bare Remote with no US marker anywhere in the posting is unconfirmed eligibility, which is a disqualifier rather than a caveat. The description scan exists to recover the ones that do confirm it, not to soften the rest.

## Keeping the roster honest

A source that goes quiet gets disabled in `config/sources.json` with the reason in its notes rather than deleted, so the next run does not re-probe it from scratch. The platforms permanently excluded on his orders stay out of the registry entirely, and a source is never enabled just to make a thin run look bigger.
