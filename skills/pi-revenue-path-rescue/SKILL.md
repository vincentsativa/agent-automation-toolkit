---
name: revenue-path-rescue
description: >-
  THE MAP for Revenue Path Rescue ($495 booking/contact path check and repair).
  Read this FIRST for anything about RPR, revenue path, booking path scans,
  booking widget checks, findings sheets, the free check form, the RPR outreach
  packets, or the InstaBox box run behind any of it. It says where every file,
  script, config, credential and state file lives, what the scanner will and will
  not print, and what to check before any claim about it. Vinny maintains nothing
  here: I do, and Fifi the dog runs it.
---

# Revenue Path Rescue, how it works and where it lives

One offer: find a measured failure on a business's booking or contact path, show
it with a screenshot, fix it for $495, retest it. 20 outreach packets per pass is
the target. The free findings sheet is the front door.

**Ownership rule (Vinny's standing order):**

| Who | What |
| --- | --- |
| Me (pi coding agent, this skill) | Maintain it. Every code, config and template change is mine, verified with the fixture suite, then mirrored to Fifi. |
| Fifi the dog (`hermes`, profile `fifi`) | Run it. Follow the operator steps in *her* copy of this skill. |
| Vinny | Sets the price, the metro, the sending address, the payment link. Nothing else. |

Two skill copies on purpose, so either agent can work after the other is gone:

| Copy | Path | Holds |
| --- | --- | --- |
| Maintainer (canonical) | `C:\Users\<user>\.pi\agent\skills\revenue-path-rescue\` | code + this file |
| Operator | `C:\Users\<user>\AppData\Local\hermes\profiles\fifi\skills\revenue-path-rescue\` | identical code + Fifi's SKILL.md |

After any edit to `scripts/`, `config/`, `box/` or `website/`, run
`python scripts/rpr.py mirror` or the two copies drift and Fifi runs stale code.

## The boundary that decides everything

| Runs on the InstaBox box `freemachine` (`m_agqyslvrg433nydcum6oqxyadm`) | Runs on this Windows machine |
| --- | --- |
| Overpass collect, website enrich | The driver `rpr.py` |
| Playwright scans, screenshots, findings PDF | Stored results, sheets, outreach packets |
| Second (confirm) scan, retest | **Everything to do with mail**: RCPT verification (port 25) and the outreach send |
|, | Free-check request reading (IMAP) |

Why: port 25 is blocked on the box and from WSL. It is open from Windows over
IPv6 only, measured this build: `gmail-smtp-in.l.google.com` answers on
`2607:…:25`, every IPv4 address times out. Any verification change must keep
trying both families or it will silently return UNKNOWN for live mailboxes.

The box also pauses itself after 30 idle minutes, ends a run at maxRunMinutes,
and caps one `exec` at 600 s. That is why long work goes in the background with
`nohup`, a PID file, `run.log` and a `DONE` file, and why the driver polls.

## File map

Code (canonical, mirrored to Fifi):

```
skills\revenue-path-rescue\
  SKILL.md                        this file
  scripts\rpr.py                  the only entry point; stdlib only
  scripts\probe.py                RCPT/MX verifier, Windows only, port 25 + DoH
  scripts\rpr_nightly_scan.py     Fifi's cron entry point (21:00 Sun-Thu); runs from <profile>\scripts\, mirrored by `rpr.py mirror`
  config\defect_table.json        the five codes, owner-facing text, evidence each code needs
  config\platforms.json           Square / Mindbody / Boulevard; verified:false blocks use
  config\platforms-test.json      fixture-only platform list
  config\offer.json               repair_price, monitoring_price, subject, body, retest line
  config\query.json               metro bounding boxes + Overpass mirrors
  config\categories.csv           category -> OSM tag
  config\sender.json              IONOS SMTP + send window + daily cap
  config\verify.json              probe timeouts, catch-all check, suppression path
  box\revenue_path_scan.py        one path, desktop pass + mobile pass, evidence
  box\runner.py                   3 workers, resume, 45 s budget, DONE, 3-failure guard
  box\enrich.py                   collect (Overpass) + enrich (path discovery) + path (one site)
  box\revenue_path_findings.py    the one-page findings sheet + the print rule
  box\selftest.py                 the fixture suite (31 checks)
  box\fixtures\                   10 fixture pages, served on the box itself
  box\templates\findings_sheet.html
  website\template.html           the offer page source (price placeholders only)
  website\build.py                fills prices from offer.json, refuses a typed price
  website\revenue-path-rescue.html  the built page; the repo copy is copied from here
  website\og-source.jpg           the supplied social card artwork (1280x720)
  website\og-card.html            plain-layout card generator, fallback only
```

Local data root: `C:\Users\<user>\workspace\revenue-path-rescue\`
(`state\` for pulled CSVs and request state, `out\runs\<run id>\` for results,
evidence, sheets, outreach, send_log.csv and before_after.md).

Box layout: `/data/workspace/revenue-path-rescue/code/` (pushed copy) and
`/data/workspace/revenue-path-rescue/data/` (prospects + runs).

The API key is read at run time from
`C:\Users\<user>\AppData\Local\hermes\profiles\fifi\skills\devops\instabox\instabox.env`
(fallback `C:\Users\<user>\.pi\agent\skills\instabox\instabox.env`). It is never
printed, logged, copied into this skill or placed in a URL.

## The one command line

```
python scripts\rpr.py doctor          # key parse, box state, price, verified platforms
python scripts\rpr.py push            # send box/ + config/ to the box
python scripts\rpr.py selftest        # push, then the 31-check fixture suite on the box
python scripts\rpr.py collect --metro suffolk_ny --category hair_salons
python scripts\rpr.py enrich          # path discovery -> prospects.csv + funnel counts
python scripts\rpr.py scan --target-qualified 20 --batch-size 50
python scripts\rpr.py findings --run <run id>
python scripts\rpr.py confirm --run <run id>      # second scan; only repeats move on
python scripts\rpr.py prepare-outreach --run <run id>
python scripts\rpr.py verify-contacts            # port 25, from this machine
python scripts\rpr.py send-outreach --run <run id>          # dry run, sends nothing
python scripts\rpr.py send-outreach --run <run id> --send   # the only thing that sends
python scripts\rpr.py check-site --url https://site.com --name "Business"   # free-check path
python scripts\rpr.py requests        # free-check requests from the inbox
python scripts\rpr.py retest --slug <slug> --run <run id>
python scripts\rpr.py changesheet --slug <slug> --run <run id>
python scripts\rpr.py mirror          # copy code to Fifi's skill folder
```

Order that must never change: selftest → collect → enrich → scan → findings →
confirm → prepare-outreach → (his word) send. A run that skipped selftest after a
code change is not evidence of anything.

## The deployed page (phantom-byte.com/revenue-path-rescue)

Live since 2026-12-13. One source, and the files that depend on it:

| File | Role |
| --- | --- |
| `skills\revenue-path-rescue\website\template.html` | **the source.** Every text edit happens here. |
| `config\offer.json` | the only place a price exists. `{{PRICE}}` and `{{MONITORING_PRICE}}` come from it, and `{{PAID_BLOCK}}` is the PayPal link. |
| `skills\revenue-path-rescue\website\revenue-path-rescue.html` | built output. Never hand-edit it, it is overwritten. |
| `workspace\phantom-byte-website\revenue-path-rescue.html` | the deployed copy. Also overwritten on every deploy. |
| `workspace\phantom-byte-website\images\revenue-path-rescue-og.jpg` | the 1200x630 social card, in service since 2026-12-13. Made from Vinny's artwork, kept as `website\og-source.jpg` (1280x720) and centre-cropped to 1200x630 with no distortion. `website\og-card.html` is the fallback generator if the card is ever replaced by a plain layout. |
| `workspace\phantom-byte-website\sitemap.xml` and `llms.txt` | the page is listed in both. Keep them in step with any slug change. |

Change and ship it in this order:

```
cd "C:/Users/<user>/.pi/agent/skills/revenue-path-rescue/website"
python build.py                  # refuses a typed price or an unfilled placeholder
cp revenue-path-rescue.html "C:/Users/<user>/workspace/phantom-byte-website/"
cd "C:/Users/<user>/workspace/phantom-byte-website"
gcloud builds submit --config cloudbuild.yaml .     # builds in Cloud Build, deploys to Cloud Run
python "C:/Users/<user>/.pi/agent/skills/deploy-offer-page/offer_page_check.py" \
  --url "https://phantom-byte.com/revenue-path-rescue" --domain https://phantom-byte.com
python "C:/Users/<user>/.pi/agent/skills/deploy-offer-page/offer_page_check.py" \
  --url "https://phantom-byte.com/revenue-path-rescue" --submit-indexnow
```

`bash deploy-site.sh` also deploys this repo, but it needs Docker Desktop running
and it reports success even when the build failed (its commands are piped to
`tail`, so `set -e` never fires). Prefer Cloud Build until that script is fixed.

**Footer standard, set by Vinny: every page he owns carries the
articles.phantom-byte.com footer, unchanged.** Not a variant, not an older
`.foot` block, not a `.footer-content` grid. The reference is the live
`https://articles.phantom-byte.com/` `<footer>` element, pulled with `curl`,
copied whole, with its CSS and its own variables. Any new page starts with it and
any page found without it is a defect to report, not a style choice.

**The footer is copied from the live articles page.** The live HTML is the
reference, never the Astro source in the articles repo. Pull it with

```
curl -s https://articles.phantom-byte.com/ -o page.html
```

then copy the `<footer>` block and every `footer`, `.logo`, `.foot-*`, `.foot-col`
and `.foot-bottom` rule, keeping its own `--purple`, `--green`, `--darker`, `--line`,
`--dim`, `--dimmer` and `--mono` values scoped to `footer` so the cream page below it
keeps its own `--line`. Two absolute links change on purpose, because
`phantom-byte.com/privacy.html` and `/terms.html` are 404 while
`articles.phantom-byte.com/privacy.html` and `/terms.html` are 200. Matching the
articles footer also means the old `.signup-form` block is gone: do not add one back.

The page's own wiring, verified live on 2026-12-13: GA `G-PDQCZE09E4`; the push
button loads `articles.phantom-byte.com/scripts/web-push-client.js`; both
free-check forms post `name`, `email`, `domain`, `message` and
`source: 'revenue-path-rescue-page'` to the contact API. `email-signup.js` is still
loaded but there is no `.signup-form` on the page, because the articles footer has
none. The push service worker registers only on https, so a `file://` preview
logging a worker error is expected, not a defect. No em dashes on the page: `grep -c "-"` must be 0.

## The two hourly jobs (set up 2026-12-13)

Both live in `profiles\fifi\cron\jobs.json`, both pinned to
`deepseek-v4.1-flash:1017` / `ollama-cloud`, both `deliver: telegram`.

| Job | Script | Id | Schedule |
| --- | --- | --- | --- |
| `RPR PAYPAL WATCH` | `profiles\fifi\scripts\rpr_paypal_watch.py` | `b03f98dcdaf2` | `0 * * * *` |
| `RPR CUSTOMER MAIL DRAFTS` | `profiles\fifi\scripts\rpr_ionos_customer_mail.py` | `18749b0cec1b` | `15 * * * *` |

**PayPal watch** reads Gmail when `C:\Users\<user>\.config\phantombyte\gmail.env`
holds `GMAIL_USER` and `GMAIL_APP_PASSWORD` (an app password, 16 characters, made
at myaccount.google.com/apppasswords with 2-step verification on), and always
reads the IONOS box as a fallback. Payments are deduped by Message-ID in
`state\paypal_seen.json`. It prints nothing when there is no news, and it said
so once when the Gmail half was missing. Check it without scanning:
`python ...\rpr_paypal_watch.py --check`.

**Customer mail drafts** is an agent job: it runs `rpr_ionos_customer_mail.py list`,
the model writes a reply per message, and the reply is appended to the IONOS
`Drafts` folder. Nothing is ever sent from there, Vinny reviews and hits send.
Handled Message-IDs go to `state\ionos_mail_seen.json`, so no message is drafted
twice. Filters in the script drop his own mail, agent-notification mail, bounces,
DMARC reports and vendor notices.

```
python "...\rpr_ionos_customer_mail.py" --check            # login, folders, drafts present
python "...\rpr_ionos_customer_mail.py" list               # JSON of new customer mail
python "...\rpr_ionos_customer_mail.py" --save-draft UID FILE
python "...\rpr_ionos_customer_mail.py" --skip UID
```

If a draft is wrong, delete it in Drafts and remove its Message-ID from
`state\ionos_mail_seen.json` so the next run drafts it again. If the reply text
must change for good, change the drafting rules in the job prompt in
`jobs.json`, not the script.

`hermes cron list / pause / resume` inside the `fifi` profile is how a job is
stopped and restarted. Editing `jobs.json` by hand means keeping `enabled`,
`state` and `next_run_at` consistent, and backing the file up first.

## What the scanner will and will not print

A code prints only when all three hold: it is on the row, its `evidence_required`
field exists in `network.json` or `dom.json`, and the screenshot for the pass
that carries the code exists and is not empty. Otherwise no sheet is written and
`sheets\SHEET_BLOCKED.log` gets a line naming what was missing. Never fill a
missing value in by hand; the sheet is a report of a measurement.

The five codes:

| Code | Measured, not guessed |
| --- | --- |
| `PATH_HTTP_ERROR` | main document status ≥ 400, or a 404 page title. Short-circuits: a dead page produces no other code. |
| `WIDGET_NOT_RENDERED` | expected widget, 0 rendered widgets after the one allowed Book click |
| `REQUIRED_REQUEST_FAILED` | a request to a verified platform host failed at network level or returned ≥ 400 |
| `FORM_NOT_FOUND` | expected form, 0 visible forms (input + submit) |
| `BAD_TEL_LINK` | a `tel:` value whose digits are not 11 starting 1, or 10 starting 2-9 |
| `SCAN_FAILED` | both passes failed. Never qualified, never a lead, never a sheet. |

Severity: high when the code appears in both passes, medium when in one. Three
`SCAN_FAILED` rows in a row stop the batch (a dead network on the box cannot burn
the pool).

Never, anywhere in this system: fill an input, submit a form, click inside a
booking widget, click anything matching pay/checkout/confirm/submit/buy/
purchase/donate, complete a booking or payment, store card data. Sending happens
only from Windows and only with `--send`.

## Fail-safes already built and proven

`selftest` runs these on the box; all 31 checks pass (2026-12-13):

- each broken fixture produces exactly its one code; each good fixture produces none
- an unreachable host is `SCAN_FAILED` with `qualified=false`
- every path stays inside 45 s + 5 s (measured per path, written to notes)
- `results.csv` starts with `qualified, defect_codes, severity, evidence_path, measured_at, notes`
- the sheet renders one Letter page, and the PDF's own page count is read back
- deleting one evidence file blocks that sheet and logs `SHEET_BLOCKED`
- the price in the sheet comes from `offer.json` and changing it changes the print
- killing the runner mid-batch and restarting it finishes with no duplicate and no loss (measured: killed after 5 of 11, resumed to 11, 0 duplicates)
- no mail transport exists in box code

## When it breaks, this is the checklist

1. `python scripts\rpr.py doctor`, key parse, box state, price, verified platforms.
2. `python scripts\rpr.py selftest`, if any fixture fails, nothing else runs.
3. `409 machine_cooldown`, the box hit max run or its abuse check; print
   `cooldownUntil` and stop. Never stop, suspend or delete the box.
4. `push` 401, the key file changed shape. The parser accepts BOM, quotes,
   `export `, CRLF and trailing spaces; it refuses a value with whitespace or
   non-ASCII. Do not hunt for another key.
5. Sheets all blocked with "content is Npx", the template grew. Shrink the
   offending block, never raise `--max-tested` to force a two-page sheet.
6. `expected: widget` on a page with no booking platform, `platforms.json` has
   no verified entry, or a false positive crept into the book-link match. The
   match is word-bounded on purpose: "playbook" and "facebook" are not booking
   pages. That exact false positive was caught on this build by scanning
   vincentsativa.com; keep the test.
7. Every address comes back UNKNOWN, port 25. Check both families from Windows
   before touching `probe.py`; a Linux or box timeout proves nothing.
8. `send-outreach` auth failure, read the password through `sender.json`
   (`password_file` + `password_key`), never copy the secret anywhere.
9. Page live but text looks old, the repo copy or the build was not refreshed.
   Re-run `build.py`, copy, redeploy, then check the page with a `?cb=` cache
   buster before believing the deploy.
10. PayPal job silent for days, run `--check`. `gmail login: NOT configured`
   means `gmail.env` is still missing; nothing else can report a Gmail-received
   payment until it exists.
11. A reply draft appears twice, the Message-ID was not recorded. Check
   `state\ionos_mail_seen.json` holds the original's Message-ID from the header,
   and never hand-edit the seen list without deleting the duplicate draft first.

## What I need from Vinny, and what I never decide

Set by him, stored in `config/offer.json` and `config/sender.json`:
`repair_price` (495), `monitoring_price` (75), `payment_link`
(`https://www.paypal.com/ncp/payment/W9RBRUWQWX43Y`, set 2026-12-13), the
sending address, the first metro and category.

Nothing schedules itself except the jobs he approved. They are created disabled
and are enabled on his word. Job shape is fixed: model pinned to
`deepseek-v4.1-flash:1017` (`provider: ollama-cloud`) and `deliver: telegram`.

Performance review, thresholds and what to change when numbers move:
`revenue-path-rescue-ops` (the companion skill). Read it before proposing any
copy, cadence or metro change.

## Closing list for this skill

Everything above is either written by this build (2026-12-13) or measured in it.
Nothing in `C:\Users\<user>\workspace\phantom-byte-website` has been touched: the
page is a local mockup until Vinny approves the deploy.
