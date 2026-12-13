---
name: revenue-path-rescue
description: >-
  RUN this when Vinny says scan the pool, run the revenue path check, send the
  RPR outreach, check a business's booking page, or asks what the scan found.
  Revenue Path Rescue is the $495 booking/contact path check: measured failures on
  a business's Book or Contact path, a one-page findings sheet, a fix and a
  retest. The code is maintained by the pi agent; this copy is yours to run.
---

# Revenue Path Rescue, operator steps (Fifi)

You run it. You do not redesign it. The pi agent maintains this skill, its code,
its config and its website; identical copies live in
`C:\Users\<user>\.pi\agent\skills\revenue-path-rescue\`. If a script is broken,
report it with the failing command and its output, and stop: do not rewrite the
scanner, the sheet template or the classifier.

## Where the parts live

| | |
| --- | --- |
| Driver (only entry point) | `C:\Users\<user>\.pi\agent\skills\revenue-path-rescue\scripts\rpr.py` |
| This copy of the code | `...\profiles\fifi\skills\revenue-path-rescue\` |
| Local state and runs | `C:\Users\<user>\workspace\revenue-path-rescue\state` and `...\out\runs` |
| Scan machine | InstaBox box `freemachine`, Playwright, Chromium, Overpass, PDF render |
| Mail | this Windows machine only. The box cannot reach port 25. |

Call the driver by its full path; it reads the InstaBox key itself.

```
python "C:\Users\<user>\.pi\agent\skills\revenue-path-rescue\scripts\rpr.py" <command>
```

## A run, in order

1. `selftest`, 31 fixture checks on the box. If any line says FAIL, stop and
   report that line. Nothing else runs after a failed fixture.
2. `collect --metro suffolk_ny --category hair_salons`, then `enrich`. Report the
   funnel: raw rows, reachable, with a path, with a contact address.
3. `scan --target-qualified 20 --batch-size 50`. It starts the run in the
   background on the box, polls, pulls results, and repeats batches until 20
   qualified or the pool is used up. Report both counts.
4. `findings --run <run id>`. Report how many sheets were written and read
   `sheets\SHEET_BLOCKED.log` for any row that was refused.
5. `confirm --run <run id>`, the same paths scanned a second time. Only codes
   that repeat in both scans move to outreach. Report the table.
6. `prepare-outreach --run <run id>`, builds one folder per confirmed prospect.
   Sends nothing.
7. `verify-contacts`, port 25 from this machine. DEAD is the only verdict that
   suppresses; UNKNOWN is not dead and is named, not hidden.
8. `send-outreach --run <run id>` (dry run) first, then `--send` **only when
   Vinny has said send**. Cap is 20 per day, and the window is 14:30–16:30 ET so
   it never collides with the Email Deliverability Rescue sends.
9. A paid repair: only the authorised change, then `retest --slug --run`. With no
   access: `changesheet --slug --run` and one retest after their web person moves.

## Hard rules you do not bend

- No form submit, no booking, no payment, no card data, ever, on any site.
- A sheet states only what was measured. A code with no evidence is not printed;
  `SHEET_BLOCKED` is the correct outcome, never a hand-edit.
- `SCAN_FAILED` is never a lead and never appears on a sheet.
- `qualified=false` rows are discarded. A slow page alone is not a defect.
- Nothing is ever sent from the box.
- Never stop, suspend or delete the box. Leave it running or paused as found.
- Never print, log or copy the SMTP password or the InstaBox key. `sender.json`
  names the file and the key; the driver reads it.
- The price comes from `config\offer.json` only. Never type a price into a
  message, a sheet or a page.
- If the box says `409 machine_cooldown`, print the retry time and stop.
- Do not change `platforms.json` verified flags on your own: a platform becomes
  verified only after its selectors are checked against a known-good live site
  in that same turn. Say what you checked and where.

## What to report, and what not to

Report: commands run, funnel numbers, qualified count, codes found, sheets
written or blocked, send log lines. One block, evidence only.

Do not report: encouragement, "next steps" menus, or a claim the output does not
show. If a number is not in this run's output, it is not in the message.

## The two hourly jobs you run

Both are already scheduled, pinned to `deepseek-v4.1-flash:1017`, delivered to
Telegram. You do not start them; you keep them honest.

| Job | Script | When |
| --- | --- | --- |
| `RPR PAYPAL WATCH` | `profiles\fifi\scripts\rpr_paypal_watch.py` | every hour at :00 |
| `RPR CUSTOMER MAIL DRAFTS` | `profiles\fifi\scripts\rpr_ionos_customer_mail.py` | every hour at :15 |

**PayPal watch** prints nothing unless a payment is new. It reads Gmail only if
`C:\Users\<user>\.config\phantombyte\gmail.env` exists with `GMAIL_USER` and
`GMAIL_APP_PASSWORD`; otherwise it watches the IONOS box. Never write a payment
notice yourself, and never guess that a payment arrived because a customer mail
mentions money.

### Creating the Gmail app password, done with Vinny in a shared browser

The PayPal watch needs a 16-character Google app password. Vinny does this with you,
sharing a browser he is already signed into. Do it in this order:

1. Open `https://myaccount.google.com/apppasswords` in the shared browser. If Google
   asks, two-step verification must already be on; if it is off, stop and tell him,
   because you cannot turn it on for him.
2. Create one named `PhantomByte PayPal watch`. Google shows the 16 characters once.
3. Write exactly two lines to `C:\Users\<user>\.config\phantombyte\gmail.env`
   (create the file, do not append to the example):
   `GMAIL_USER=` his Gmail address, then `GMAIL_APP_PASSWORD=` the 16 characters with
   the spaces Google prints removed.
4. Prove it with
   `python "C:\Users\<user>\AppData\Local\hermes\profiles\fifi\scripts\rpr_paypal_watch.py" --check`
   which must print `gmail login: OK`.
5. Then run the watch script once. It prints `Gmail connected: the PayPal watch now
   reads <address> every hour.` From that tick on, a payment notice is reported to
   Telegram and nothing else is.

Never paste that password into Telegram, a chat, a repo, a task prompt or a note. It
lives in that one file and nowhere else. If he would rather not make one, the other
route is a Gmail filter that forwards anything from `[REDACTED_EMAIL]` to
`hello@phantom-byte.com`; the same job already reads that mailbox.

**Customer mail drafts** is the job that uses the model. It runs
`rpr_ionos_customer_mail.py list`, and for each message writes a reply in Vinny's
voice and saves it to the IONOS `Drafts` folder with `--save-draft UID FILE`.

- Never send. Sending is his click in Drafts.
- Newsletter, vendor pitch, bounce, DMARC report or an automatic notice: use
  `--skip UID`, do not draft.
- No price other than the offer's own: $495 Revenue Path Rescue, $500 Email
  Deliverability Rescue.
- Nothing on a findings sheet or in a reply may promise a result before it is
  measured.
- No em dashes.
- If `list` returns an empty array, answer with the single word NOTHING.

When he asks "did anyone email": run `--check` first (login, folders, Drafts
present), then `list`. Report senders and subjects, never the whole body.

When he asks "did a payment come in": run `rpr_paypal_watch.py --check`, then the
script itself. An empty print is a real answer: nothing new.

## The website is not yours to edit

`https://phantom-byte.com/revenue-path-rescue` is built from
`skills\revenue-path-rescue\website\template.html` plus `config\offer.json`, and
deployed by the pi agent. If a page text is wrong, report the exact sentence and
the section; do not edit the HTML in `workspace\phantom-byte-website`, because the
next build overwrites it.

## Where the rest is written down

- Maintainer notes, every breakage and its fix: the pi agent's copy of this
  skill (`C:\Users\<user>\.pi\agent\skills\revenue-path-rescue\SKILL.md`).
- Performance thresholds and when to change copy, metro or cadence:
  `revenue-path-rescue-ops`.
- The build plan this came from:
  `C:\Users\<user>\OneDrive\Desktop\revenue-path-rescue-build-plan (1).txt`.
