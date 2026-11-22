# Resolving a direct employer apply page from a board row

The aggregators that carry the in-band hourly, part-time and contract work (Himalayas above all) do not publish an external apply link. Their own Apply button is a signup wall, which his rule forbids. The lead is only shippable once the employer's own job page is found, and that page is what goes in the report.

Resolution runs in two tiers, and the order matters: the deterministic ATS lookup is cheap and stable, open-web search is expensive and drifts.

## Tier 1: ask the ATS directly (deterministic, unattended)

Before searching anything, ask Greenhouse, Lever and Ashby whether this company carries this role. No search engine is involved, so it cannot be rate-limited or poisoned.

```python
def slug_variants(company):
    base = re.sub(r"[^a-z0-9 ]", "", company.lower())
    words = [w for w in base.split() if w not in ("inc", "llc", "ltd", "corp", "corporation", "co", "the", "group", "company")]
    return ["".join(words), "".join(words[:3]), words[0], "-".join(words)]

# greenhouse: https://boards-api.greenhouse.io/v1/boards/<slug>/jobs  -> absolute_url
# lever:      https://api.lever.co/v0/postings/<slug>?mode=json      -> hostedUrl
# ashby:      https://api.ashbyhq.com/posting-api/job-board/<slug>   -> jobUrl
```

Match the role with a word-overlap ratio, not equality: strip to words of four characters or more and require at least 0.6 of the posting title's words to appear in the ATS title. Titles carry suffixes like `(part-time)` or a location, so exact match loses real postings.

Measured on a live candidate set of 52 board rows: 35 resolved to an employer page, and `verify.py` then classified 22 as live. The same 52 rows produced one live lead before this stage existed. Coverage is partial by construction, since a company on Rippling, Dayforce or its own portal will not answer to these three APIs.

## Tier 2: open-web search (best-effort, unstable)

Both free search surfaces degrade automated traffic, and the failures look like missing results rather than blocked requests:

- **Bing RSS** (`https://www.bing.com/search?q=...&format=rss`) is the only scriptable surface that returns real result links, but after a burst it answers with dictionary pages, unrelated government sites or a single nonsense result. One good query followed by three bad ones is normal, so never read an empty batch as proof the posting does not exist.
- **DuckDuckGo Lite through scrapling** returns 200 with a challenge page whose links parse as google.com entries, and its clean results are mostly ads and staging subdomains.
- **Guessing careers URLs.** `company.com/careers`, `/jobs`, `/apply` on a slug built from the company name resolved 3 of 17 companies and two of those three were landing pages with no job on them. Company domains do not follow the slug.
- **Fetching Workday, iCIMS, Dayforce or Taleo with requests.** Those pages render client-side. A 200 response with an empty body is not a missing job, it is a page that needs a browser.

When search does return a candidate, only accept a page that belongs to the employer: the employer's own domain, or an ATS host whose path names the company. A mirror that repeats the title on someone else's board is not an apply path, and accepting it is how a wrong employer ends up in the report.

## Tier 3: the automation browser (for the remainder)

One `browser_exec` call drives Bing across the whole candidate list, writing each result to a JSON file as it lands:

```python
new_tab("https://www.bing.com/search?q=" + q)
wait_for_load(); time.sleep(1.5)
res = js("Array.from(document.querySelectorAll('li.b_algo h2 a')).map(a=>[a.innerText.slice(0,90),a.href]).slice(0,6)")
```

Bing wraps every result in `bing.com/ck/a?...&u=a1<base64url>`. Strip the `a1` prefix and base64url-decode; padding is already stripped and needs re-adding:

```python
import base64, re
def decode(href):
    m = re.search(r"[?&]u=a1([^&]+)", href)
    if not m:
        return href
    s = m.group(1) + "=" * (-len(m.group(1)) % 4)
    return base64.urlsafe_b64decode(s).decode("utf-8", "replace")
```

Take the first employer-domain or employer-ATS result, reject board hosts outright, then load the page and require at least half the job title's words plus the company name in `document.body.innerText`. Record the page title and a snippet beside the URL so the check is auditable later.

## Reading the result honestly

- **A careers-portal URL is not a requisition page.** `carenethealthcare.com/careers` or `mrocorp.com/careers` loads, but the specific job lives behind a JS search. Label those leads as portal applications in the report; do not present them as a direct requisition.
- **A page that times out on navigation is unverified, not dead.** Re-run the timed-out URLs once in a fresh named session before dropping them.
- **Job-board mirrors of the same posting do not count.** `wayup`, `helpwelp`, `workfromanywhere` and similar mirrors will confirm the title and still fail the apply-path rule.
- **Two leads per company at most.** When a company has several in-band roles, pick the best one or two rather than stacking the list with one employer.
- **Report the tier that resolved each lead.** A lead found through the employer's ATS and one found through a browser search are equally valid, but only the ATS path repeats unattended tomorrow.

## Where the time goes

Budget one browser call per 20 to 25 searches and one per 15 to 20 page reads. Searching and reading in the same call and writing to the results file inside the loop is what keeps a 75-candidate sweep from losing its progress to a timeout.

Test any change to the matching rules against five known-good and five known-bad rows by calling the function directly. A full pipeline cycle costs minutes per iteration, so iterating the design through full runs is what turns a small edit into a lost session.
