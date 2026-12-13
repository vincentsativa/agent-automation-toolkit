---
name: revenue-path-rescue-ops
description: >-
  Performance, thresholds and change decisions for Revenue Path Rescue. Read it
  before changing the outreach copy, the subject line, the metro, the categories,
  the send cadence or the price, and before reporting how the campaign is doing.
  It owns the numbers (state/performance.csv), the pass metric, the cron registry
  and the rule for when a number says "edit this" rather than "wait".
---

# Revenue Path Rescue, performance and change decisions

One pass, per the build plan: 20 qualified prospects scanned, confirmed, sent.
The pass is **one paid repair within seven days of the send**. Views, replies and
free checks are not the pass.

## Where every number comes from

| Number | Source | Command |
| --- | --- | --- |
| rows scanned, qualified, rate, severity split, sheets, packets, sent, send errors | `state\performance.csv` | `python scripts\rpr.py perf` |
| funnel per collect/enrich | box `data/funnel.json`, pulled to `state\funnel.json` | `collect` / `enrich` output |
| exactly what left the machine | `out\runs\<run id>\send_log.csv` | one line per recipient |
| evidence behind a finding | `out\runs\<run id>\evidence\<slug>\network.json` + `dom.json` | `pull --evidence` |
| what was blocked and why | `out\runs\<run id>\sheets\SHEET_BLOCKED.log` | `findings` output |
| verdicts on contact addresses | `state\verify.csv` + `state\suppression.tsv` | `verify-contacts` |

Never quote a number from memory, from a previous turn or from this file. Run
`perf` in the turn the number is quoted. `perf` recomputes from the result files
and rewrites the row, so a re-run is the correction.

## Baselines and what counts as a real change

Measured at build time (2026-12-13): OSM Suffolk County, `shop=hairdresser` = 112
businesses of which 23 carry a `website` tag; `leisure=fitness_centre` = 78 of
which 31. The qualified rate on real sites is **unknown until the first batch
runs**. Do not guess it, and do not promise a qualified count before scanning.

| Reading | Meaning | Decision |
| --- | --- | --- |
| qualified rate under 5% | the source is thin, not the scanner | widen in this order: add `contact:website` (already in the collect), add the second category, add `shop=beauty` then `shop=car_repair`, then add metros (`nassau_ny`, then the NYC boxes). Only then consider a new source. |
| qualified rate 5–20% | normal for this source | keep scanning, report the rate per run |
| `SCAN_FAILED` share over 10% | a network or browser problem on the box | stop sending, run `selftest`, then check the box's `/data` free space and Chromium path |
| any `SHEET_BLOCKED` line | a row had a code without its evidence | that row does not go to outreach; fix the evidence path, never hand-edit the sheet |
| UNKNOWN verdicts over 30% | port 25 reachability | check both families from Windows (IPv6 answers, IPv4 times out on this host); DEAD is the only suppressing verdict |
| 20 sent, 0 replies after 7 days | the subject line or the first sentence is wrong | change ONE variable at a time, keep the rest byte-identical, run 20 more, compare reply rate per subject |
| replies coming but no payment after 20 sends | the offer page or the price framing | check the free-check requests that arrived and were not answered, then the page's paid button state (`payment_link`) |
| one paid repair within 7 days of the 20 | the pass | record it, then the retest is the next deliverable |

Reply rate is tracked **per subject line**, never as one blob. A change to the
body, the subject and the price in the same week teaches nothing.

## The cron registry (what is set up, what is not running)

Jobs live in `C:\Users\<user>\AppData\Local\hermes\profiles\fifi\cron\jobs.json`
(Fifi's Hermes cron, not the WSL one and not Windows Task Scheduler). All three
are created **disabled**; nothing fires until Vinny says start, then they run
from Monday.

| Job | Script (`profiles\fifi\scripts\`) | Schedule | What it does |
| --- | --- | --- | --- |
| `RPR NIGHTLY SCAN` | `rpr_nightly_scan.py` | `0 21 * * 0-4` (9pm Sun–Thu) | selftest, scan to 20 qualified, findings, confirm, prepare packets. Sends nothing. |
| `RPR FREE CHECK REQUESTS` | `rpr_requests_check.py` | `0 8 * * 1-5` (8am Mon–Fri) | reads the inbox for free-check requests, runs `check-site` on each new one, reports |
| `RPR OUTREACH SEND` | `rpr_outreach_send.py` | `30 14 * * 1-5` (2:30pm Mon–Fri) | `send-outreach --send`, cap 20, reports the send log |
| `RPR PAYPAL WATCH` | `rpr_paypal_watch.py` | `0 * * * *` (hourly) | reports a new PayPal payment. Reads Gmail when `C:\Users\<user>\.config\phantombyte\gmail.env` holds `GMAIL_USER` and `GMAIL_APP_PASSWORD`, and always reads the IONOS box as a fallback. Silent when there is no news. |
| `RPR CUSTOMER MAIL DRAFTS` | `rpr_ionos_customer_mail.py` | `15 * * * *` (hourly) | reads customer mail about either offer, the model writes the reply, `--save-draft` puts it in IONOS Drafts, Telegram says what is waiting. Never sends. |

### Operating the two hourly jobs

Both are live. The PayPal job's Gmail half needs one thing only Vinny can produce:
a Google app password saved as `gmail.env`. Until that file exists the job says so
once and keeps watching IONOS; the first hour after the file appears it posts
"Gmail connected" once, so a silent hour is never mistaken for watching Gmail.
Proven 2026-12-13: with a throwaway file in place the script reached Google's
login and reported `AUTHENTICATIONFAILED`, so the only thing outstanding is the
real 16-character password, not the code.

| Symptom | Check | Fix |
| --- | --- | --- |
| no PayPal message ever | `rpr_paypal_watch.py --check` | `gmail login: NOT configured` means `gmail.env` is missing. Nothing else can see a Gmail-received payment. |
| a payment reported twice | `state\paypal_seen.json` | the Message-ID was not stored; add it and delete the duplicate Telegram message |
| drafts piling up wrong | `rpr_ionos_customer_mail.py --check`, then read Drafts | delete the draft, remove its Message-ID from `state\ionos_mail_seen.json`, fix the drafting rules in the job prompt |
| a real customer mail never drafted | `list` | a sender filter is too broad; the skip list is in the script (`SKIP_SENDERS`, `SKIP_SUBJECTS`) plus `USER` |
| job silent for hours | `jobs.json` `last_status` / `last_error` | one bad run is fine; three in a row means the credential or the network |

The draft job costs model tokens only when there is mail: with an empty list it
answers NOTHING and stops. Keep that behaviour; a prompt that chats on empty
runs turns an hourly job into an hourly bill.

Drafts are created with a real `In-Reply-To` and `References` from the original
message, so a sent reply threads correctly. Never send from the script: sending
is Vinny's click in the IONOS Drafts folder.

### Deploying or changing the offer page

The page lives at `https://phantom-byte.com/revenue-path-rescue`. Source of truth
is `skills\revenue-path-rescue\website\template.html` plus `config\offer.json`;
`build.py` produces the HTML and refuses a typed price. Full procedure, including
the Cloud Build deploy, the audit and IndexNow: the `revenue-path-rescue` skill,
section "The deployed page". Do not edit the copy in `workspace\phantom-byte-website`
directly, it is overwritten by the next deploy.

Fixed on all three: `model: deepseek-v4.1-flash:1017`, `provider: ollama-cloud`,
`deliver: telegram`. They are `no_agent` scripts, so the number in the Telegram
message is the script's own output.

Why 21:00 and 14:30: the Email Deliverability Rescue campaign stages the buyer
queue at 00:00 and sends at 09:00, stages the agency queue at 09:30 and sends at
13:00, all through the same IONOS mailbox. RPR scans at night when the box is
idle and sends at 14:30–16:30, clear of both windows and of the IONOS meter.

Check without running anything:

```
python -c "import json;d=json.load(open(r'C:\Users\<user>\AppData\Local\hermes\profiles\fifi\cron\jobs.json'));print([(j['name'],j['schedule']['display'],j['enabled']) for j in d['jobs']])"
```

## Changing the offer, the price or the page

1. Edit `config\offer.json` only. Never type a price into a script, a template, a
   sheet or an email.
2. `python website\build.py`, it refuses to write the page if a typed price that
   is not `repair_price` or `monitoring_price` appears, or if a placeholder is left.
3. `python scripts\rpr.py selftest`, AT10 proves the sheet follows the same field.
4. `python scripts\rpr.py mirror` so Fifi runs the same code.

## When this skill itself gets edited

Edit it when a threshold was wrong in practice, when a new failure mode cost a
run, or when a decision rule produced a bad call. Every such edit names the
measured number that caused it. The pi agent owns this file; the Fifi copy is a
read-only mirror for the operator.
