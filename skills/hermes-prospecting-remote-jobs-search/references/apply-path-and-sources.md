# Apply Paths and Direct-Apply Sources

A posting only counts as a lead when Vinny can reach the employer's form or inbox without creating an account on a job board. This file covers what qualifies, how the pipeline finds the employer link behind a listing, which boards gate applications, and the API recipes for adding employers directly.

## What counts as a direct apply path

Three things qualify, in order of preference:

1. A direct application email in the posting or on the employer page. Vinny prefers email, and it survives any bot wall, so it is reported as `Apply by email: <address>`.
2. The employer's own careers page, including a careers page hosted on their own domain.
3. An ATS form hosted for that employer on Greenhouse (`job-boards.greenhouse.io`, `boards.greenhouse.io`), Ashby (`jobs.ashbyhq.com`), Lever (`jobs.lever.co`), Workable, BambooHR, Recruitee, Workday, SmartRecruiters or any other host in `common.ATS_HOSTS`.

Nothing else. A job board listing URL is not an apply path even when the board shows an Apply button, because that button usually lands on the board's own registration page first.

`common.has_direct_apply(row)` is the single decision point. It returns true when `apply_email` is set, or when `apply_url` is set and is neither an aggregator host nor a junk URL.

## Why the fallback had to go

The original `record()` in `collect.py` ended with `row["apply_url"] = hint or link or row["url"]`, so any posting whose feed carried no external link inherited the board's own listing URL and was reported as an application. Twenty leads could therefore be twenty signup pages. The fallback is removed: no employer target means `apply_url` stays empty, and `verify.py` marks the row `unverified` if it cannot resolve one.

## Resolution order in verify.py

1. If `apply_url` is set and is not a board host or junk URL, verify that page directly.
2. Else if `apply_email` is set, the row is live by email with no fetch needed.
3. Else if the row's `url` is not a board host, treat it as the employer page, which is correct for Himalayas `applicationLink` and for employer-hosted feeds. Verify it directly.
4. Else fetch the board listing once and extract the employer target with `common.resolve_apply_from_listing()`: it scores anchors that say apply or application, boosts ATS hosts, and drops board hosts, junk paths, social links and anything relative to the board itself. A direct email found on the page also satisfies the rule.
5. If nothing usable is found, the verdict is `unverified` with the evidence `no direct application path (board page only, no employer link found)`, and `report.py` refuses to ship that row.

A board redirect endpoint is not a path either. RemoteOK's `/l/<id>` resolves straight back to its own listing page, so following it proves nothing and must not be used as a direct target.

## Boards checked, and how they gate

- Jobicy: account signup and data collection before the employer form. Disabled in `sources.json` and blocklisted in `rules.json`. Never re-enable.
- RemoteOK: `/l/<id>` redirects back to the same listing. Only rows whose API carries a real `apply_url` are usable, which is a small minority.
- We Work Remotely: unfetched listings show `Create an account to view full job details` and Apply points at `/job-seekers/account/register`. Only postings whose feed body already contains the employer link survive.
- Himalayas: `applicationLink` usually points back at himalayas.app, which is behind a Cloudflare challenge, so those rows come back blocked. When `applicationLink` is the employer's own page it is usable.
- Arbeitnow: returns country domains such as `arbeitnow.ch` and `arbeitnow.fr`, all board-hosted copies with no outbound employer link. Treat every arbeitnow domain as a board.
- Remotive: listing pages are open and often expose `Apply for this position` pointing at the employer, so page-level resolution works there.
- Working Nomads, NoDesk, HN job feeds: open pages, resolution works when the posting carries an employer link or email.
- HN Who is hiring: richest direct-apply source, because comments routinely carry `jobs@` addresses and company URLs. Verify the comment's own date, not the thread date.

Board detection is by host and by host token, not by an exact hostname list. `BOARD_TOKENS` in `common.py` catches country domains and subdomains: jobicy, remoteok, weworkremotely, himalayas, nodesk, jobspresso, workingnomads, arbeitnow, remotive, indeed, glassdoor, ziprecruiter, wellfound, builtin, jooble, talent.com, upwork, contra, micro1, flexjobs, freelancer, peopleperhour, toptal.

## Junk targets that are never an application

`JUNK_URL_TOKENS` in `common.py` rejects privacy policies, terms, cookie notices, legal pages, unsubscribe links, login and register pages, `life-at` culture pages, about-us, contact-us, newsroom, blog and press pages, job-seeker marketing pages, career-services pages and premium upsells. A lead whose only external link is one of those has no apply path, and a report that prints `Apply: <privacy policy>` is worse than a short list.

## Adding employers directly (the ATS class)

The `ats` adapter reads `config/companies.json` and pulls remote postings straight from the vendor APIs. Every row carries the employer's own application URL, so there is no board wall and no resolution needed.

Greenhouse:

```
https://boards-api.greenhouse.io/v1/boards/<slug>/jobs?content=true
```

Fields used: `title`, `absolute_url`, `location.name`, `first_published`, `updated_at`, `content`, `company_name`. The content payload can exceed 10 MB for a large board, so `fetch(..., max_bytes=20000000)` is required or the JSON decode fails on a truncated body. Only rows whose `location.name` contains `remote` are collected.

Ashby:

```
https://api.ashbyhq.com/posting-api/job-board/<slug>
```

Fields used: `title`, `jobUrl`, `applyUrl`, `isRemote`, `location`, `publishedAt`, `employmentType`, `descriptionPlain`. `applyUrl` ends in `/application` and is the cleanest direct target.

Lever:

```
https://api.lever.co/v0/postings/<slug>?mode=json
```

Fields used: `text`, `hostedUrl`, `applyUrl`, `categories.location`, `categories.commitment`, `createdAt`, `descriptionPlain`, `workplaceType`. Remote is read from `categories.location` plus `workplaceType`.

Before adding a slug, probe it. A 404 costs a fetch and contributes nothing, and a board with no remote rows adds noise:

```bash
PY311="C:/Users/<user>/AppData/Local/Programs/Python/Python311/python"
$PY311 -c "import json,urllib.request as u;d=json.load(u.urlopen('https://boards-api.greenhouse.io/v1/boards/<slug>/jobs'));j=d['jobs'];print(len(j), sum(1 for x in j if 'remote' in (x.get('location') or {}).get('name','').lower()))"
```

Keep the list to employers that actually hire remote in the US. A slug that returns jobs but no remote rows is dead weight in the config, and one that returns hundreds of stale requisitions adds verification cost without fresh supply.

## Verifying a resolution change

Run the pipeline on a throwaway date first, then inspect the artifacts directly rather than trusting the console output:

```bash
PY311="C:/Users/<user>/AppData/Local/Programs/Python/Python311/python"
cd "C:/Users/<user>/AppData/Local/hermes/skills/prospecting/remote-jobs-search/scripts"
$PY311 collect.py --date 1999-01-01 --only ats
$PY311 prefilter.py --date 1999-01-01
$PY311 verify.py --date 1999-01-01 --cap 60 --workers 4
$PY311 - <<'EOF'
import json, os, sys
sys.path.insert(0, '.')
import common as C
rows = [json.loads(l) for l in open(os.path.expanduser('~/job-search/1999-01-01/verified.jsonl'))]
live = [r for r in rows if r['verify']['verdict'] == 'live']
print('live', len(live), 'direct', sum(1 for r in live if C.has_direct_apply(r)))
print('board urls', sum(1 for r in live if r.get('apply_url') and C.is_aggregator_url(r['apply_url'])))
print('junk urls', sum(1 for r in live if r.get('apply_url') and C.is_junk_url(r['apply_url'])))
EOF
rm -rf "$HOME/job-search/1999-01-01"
```

Check three numbers every time: how many live rows carry a direct apply path, how many board URLs slipped through, and how many junk URLs slipped through. The last two must both be zero. Delete the throwaway run folder afterwards so the ledger and the daily folders stay clean.

## Failure modes to expect

- A board page that needs JavaScript returns a challenge page with HTTP 403 and almost no text. That is `blocked`, never `live`, and scrapling's plain fetcher will not defeat Cloudflare.
- A feed row can carry no company, no pay and no apply link, yet still look complete in the pack. Read `apply_url` and `apply_email` before selecting it.
- A dead employer page with a contact email must stay dead; the email shortcut only upgrades blocked or unknown verdicts.
