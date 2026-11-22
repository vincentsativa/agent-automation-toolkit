# Vetting a job source before it is wired in

Run this checklist before a new source is added to the daily job, and write the answers down in the reply that proposes it. A source that fails step 4 or 5 does not go in as-is, however good its volume looks.

## 1. Read the provider's own page, not a review

Find the MCP or API docs page on the provider's own domain and quote the sentence that states the price. "Free" with no sentence behind it is not verified. Note which parts are public, which need an account, and which are paid, because the paid features are usually the ones a job seeker never touches (employer postings, promoted placement, premium subscriptions) while the search tools are the free ones.

## 2. Count the calls the pass will make

Searches times sources times the number of keywords, plus one call per posting read in detail. Compare that against the documented free allowance and state the monthly total. A free tier that covers a week of daily runs is not free at a daily cadence, and the user decides the size before it is wired.

## 3. Prove it with one real call

A docs page is a claim. Make one unauthenticated request and read actual rows back. For an MCP server that means a fresh Hermes process calling `mcp_<server>_<tool>`; for a JSON API, one request that prints the fields you intend to use. A connection test alone proves nothing about what the tools return.

## 4. Check the apply path in a browser, because the docs never say it

This is the step that disqualifies sources. Open one real posting and read the apply anchor's href. A board whose Apply button points at its own `/signup` or `/login` is an account wall, and Vinny's gate forbids account walls and board listings, so that source cannot ship leads until the pass resolves the employer's own ATS page for every candidate.

Signals to look for in the anchor list: a `signup/talent`, `login`, `register` or `redirect=` URL, versus a `boards.greenhouse.io`, `jobs.lever.co`, `jobs.ashbyhq.com`, `apply.workable.com` or employer-domain URL. A public API field named `applicationLink` is not proof of an employer page either, so read where it actually goes.

## 5. Decide the gate verdict

- Direct employer apply link present: the source can supply leads.
- Board or account-wall link only: the pass must resolve the employer page per candidate and drop the ones it cannot resolve, with the drop count in the report.
- No employer page and no way to resolve one: the source cannot supply leads, whatever its volume.

## Sources already vetted

**Himalayas** (`https://mcp.himalayas.app/mcp`, MCP, 79 tools). Public read tools are free and need no key or card: `search_jobs`, `get_job_details`, `get_related_jobs`, `get_salary_data`, `search_companies`, `get_remote_work_statistics`. Profile, application tracker, talent search and employer tools need a free account through OAuth. Paid items are employer posting extras and the Plus subscription, none of which a search pass calls. Rate limits are built in and described as generous for individual use.

Apply path: every posting's Apply button goes to `himalayas.app/signup/talent?redirect=...`, an account wall, and the public JSON API's `applicationLink` is also a `himalayas.app` URL with `utm_source=api`. Leads therefore have to be re-resolved to the employer's own ATS or careers page, and the apply field must never be a Himalayas signup URL. Job pages sit behind a Cloudflare check that answers 403 to scripted clients and clears in a real browser after a short wait.

Attribution is a licence condition: print the source as Himalayas with a link to `himalayas.app` wherever the jobs are shown, and use the API's `applicationLink` unchanged if the API is what supplied the row.

**agent-data / Job Search plugin** (removed from the daily job, kept here as a record of why). 100 metered calls a month free, then about $0.008 per call, so roughly 360 calls a month is a few dollars. Every search and every posting read is a call. It needs an API key from the provider; the browser sign-in route depends on the host allowing symlinks, so check the auth route against the host before promising it will work, and prefer the key path. Its apply links come from employer pages, but the volume math is the reason it was dropped from a daily cadence rather than the quality.
