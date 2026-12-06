# Employer-side verification for job postings

Aggregator listings go stale silently. Treat the employer ATS as the source of truth for both live status and pay.

## Greenhouse (most common)

Board, job list:

    https://boards-api.greenhouse.io/v1/boards/<token>/jobs
    https://boards-api.greenhouse.io/v1/boards/<token>/jobs?content=false

Single job, authoritative status, `updated_at` and full description:

    https://boards-api.greenhouse.io/v1/boards/<token>/jobs/<job_id>

Parse `title`, `location.name`, `updated_at`, and the HTML `content` (strip tags, unescape entities). Public posting URL: `https://job-boards.greenhouse.io/<token>/jobs/<job_id>`.

The board token is usually the company's domain stem (`yipitdata`, `cresta`, `tines`, `veeamsoftware`), not the brand spelling in the aggregator title. Try both before concluding a company has no board.

## Ashby

    https://api.ashbyhq.com/posting-api/job-board/<token>

Returns `jobs[]` with `title`, `location`, `publishedAt`, `jobUrl`, `descriptionHtml`. Public URL: `https://jobs.ashbyhq.com/<token>/<job-uuid>`. Many Ashby postings carry two or more pay bands for different state sets; quote the band for the candidate's location and note the other.

## Lever

    https://api.lever.co/v0/postings/<token>?mode=json

## Fallback

When no API answers, fetch the company career page with scrapling (`Fetcher.get(url, timeout=60)`) and check for the role text plus an apply control. If the page is JS-rendered and yields nothing, that is an unverified posting: move it to the killed section instead of asserting it live.

## Locating the employer apply URL

Every report line needs a 200-checked apply URL. Work outward from the source posting:

- **WeWorkRemotely RSS.** Parse `<item>` blocks and regex `https?://[^\s<"]+`; filter out `weworkremotely.com`, `imgix`, `s3.amazonaws.com` logo hosts. The remaining link is usually the employer endpoint (a Manatal smartlink, an ATS, or the company site).
- **WWR detail page.** `Fetcher.get(url)` and collect absolute hrefs, dropping CDN, social and logo hosts. The visible Apply control is JS-driven and produces nothing; a hit here is a bonus, not the plan.
- **Greenhouse** token guess from the company name gives `https://job-boards.greenhouse.io/<token>/jobs/<id>`; confirm with the single-job API and quote its `location.name` and `updated_at`.
- **Manatal career pages** (`https://careers-page.com/<account>/`): the index lists `/job/<CODE>` links whose `<title>` is the role, so fetch them in a thread pool and match on title. This is the employer's real posting even when the aggregator only shows a tracking smartlink.
- **Breezy** boards live at `https://<account>.breezy.hr/p/<posting-slug>`, usually linked straight from the company's `/careers` page.
- **iMerit-style portals**: their careers page links out to `https://app.scholars.net/jobs/<n>`; the shell is JS-only but 200s, which is enough to cite as the application endpoint.
- **SmartRecruiters** board probe: `https://api.smartrecruiters.com/v1/companies/<Name>/postings` answers `totalFound: 0` for companies that do not use it, so a zero there is not evidence of no openings.

Check every candidate with a plain `urllib.request` GET and print status plus `<title>`; a 403 from a bot-hostile page means fetch it with scrapling instead, not that the URL is dead.

## Pay extraction

Strip HTML, collapse whitespace, then match bare amounts and keep the context window:

    re.findall(r'\$\s?\d[\d,.]*\s?(?:K|k)?(?:\s*(?:-|to)\s*\$?\s?\d[\d,.]*\s?(?:K|k)?)?', text)

Print 120 characters either side of each match rather than the whole posting; that window shows whether the figure is a base range, an OTE split, an hourly rate or a per-task rate, which changes the tier it belongs to.

## RemoteOK and RSS feeds

RemoteOK's API returns JSON with a leading metadata object; keep only entries containing a `slug`. WeWorkRemotely's RSS gives `title`, `region`, `category`, `link`, and detail pages carry the rate and closing date.
