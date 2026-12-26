# Agent Automation Toolkit

Production scripts, scheduled cron jobs, and reusable skill definitions running seven autonomous agents across three harnesses (Hermes, Pi and Muse). Built as a live multi-host automation runtime rather than a demo.

Every piece of this repository exists because a previous run reported success that was not true.

- A keyword report went out with the attachment missing, because the send was handed a path
  Windows Python could not resolve. `scripts/email-ops/imap_readback.py` now re-reads the
  inbox and compares the attachment's decoded byte length to the file on disk.
- A backup job failed for many consecutive runs behind a global pre-push guard, with an
  error that pointed at the repository rather than at the hook.
  `scripts/devops/hermes-backup-restore/scripts/hermes-backup.py` runs every git call with
  a timeout and a non-zero exit, so a failed push is a failed run.
- Aggregator "Apply" buttons pointed back at the aggregator, and the pipeline dropped
  in-band work as "no direct application path" even when the job existed.
  `scripts/job-search/resolve_employer.py` finds the employer's own posting, and `verify.py`
  fetches that page and classifies it live, dead, blocked or unknown, a blocked fetch is
  not a verified lead.

That rule, *verify before you report*, is the design constraint behind most of the code,
the cron jobs, and the skills. Jobs print nothing when healthy and something when not,
because a status line that is always printed stops being read.

## Live Output

Those checks are what let the publishing side run unattended without false success reports.
This toolkit powers a production multi-agent publishing pipeline. Autonomous agents handle
research, drafting, formatting, and cross-platform distribution for technical articles,
tutorials, and pins, while deterministic verification hooks and human-in-the-loop gates
control architecture and final sign-off. Live output from this system:

- [articles.phantom-byte.com](https://articles.phantom-byte.com) - published articles, the
  agent system's primary output.
- [dev.to/phantom-byte](https://dev.to/phantom-byte) - tutorials and scripts being developed
  further.
- [pinterest.com/PhantomByteAI/pins](https://www.pinterest.com/PhantomByteAI/pins/) - visual
  distribution output, scripts under active work.
- [phantom-byte.com/about.html](https://phantom-byte.com/about.html) - the skills and approach
  behind this system.

Which agent or script produces each of those is listed in
[`docs/output-samples.md`](docs/output-samples.md).

## What is in here

| Path | Contents |
| --- | --- |
| [`scripts/`](scripts) | 164 runnable scripts (Python, Bash, Node), grouped by domain and by running agent |
| [`skills/`](skills) | 453 skill definitions: 407 Hermes (294 active, 113 retired), 28 Pi, 6 Fifi, 7 InstaBox and 5 Muse, each with bundled `references/`, `scripts/` and `templates/` |
| [`extensions/`](extensions) | The Pi harness extensions: a browser tool, a context manager, the Ollama model sync and a vision proxy |
| [`crons/`](crons) | 60 scheduled jobs across the four Hermes agents, each with expression, runner type, model, preloaded skills and full instruction |
| [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) | How the three harnesses and seven agents fit together |
| [`docs/muse.md`](docs/muse.md) | The Muse lane: the planning, design and social surface, and how it bridges to the local agents |

Python 3.9+ and the standard library cover most of it; `playwright`, `requests`, `scrapling`
and `weasyprint` appear only where a script requires them. Bash covers the shell helpers;
Node 18+ covers the 25 `.mjs` files.

## How it fits together

Three harnesses, seven agents. **Hermes** (an open-source agent with its own home directory,
skills, memories, cron scheduler and Telegram gateway) runs in four places:

- **WSL Hermes** on the Linux dev box (`frank` mailbox, agent 2): its own home directory,
  a 38-job cron table and a nightly backup.
- **Windows Hermes** on the Windows workstation (`karma` mailbox, agent 3): the
  Windows-native twin, with its own skills, a 10-job cron table and its own backup. It also
  runs its own skill library: `hermes-skill-library-management` audits which skills were
  actually read, disables the dead ones instead of deleting them, and records the result in
  a curator ledger.
- **Fifi**, a separate Hermes profile on the same Windows machine, with its own home, skills
  and a nine-job cron table. Fifi runs the Revenue Path Rescue campaign: a nightly
  booking-path scan across a prospect list, the weekday outreach send, an hourly
  customer-mail drafter, a weekday free-check request pull and an hourly PayPal watcher,
  alongside the daily remote-jobs finder, the nightly backup of the profile itself and
  the two Meta App Wake jobs for the Pinterest and X posts files. Its default
  model moved to `deepseek-v4.1-flash:1214-cloud` on `ollama-cloud`.
- **InstaBox Hermes** on the InstaBox cloud VM (`freemachine`), the same harness running in
  the cloud with a three-job cron table.

**Pi** (this coding agent) runs in two places:

- **Windows Pi** on the workstation, handling the public sites and deployment work. New
  procedure is written here first: the Revenue Path Rescue skills, their scanner and the
  nightly scan script were authored on Windows Pi and then copied into the Fifi profile.
- **InstaBox Pi** on the same cloud VM.

**Muse** is the third harness. It is a hosted personal agent with its own memory, skills,
scheduled jobs, browser and secure credential vault. It is the planning, design and social
surface the human works in: it shapes build ideas into briefs for Pi and coordinates with
the Hermes agents over a private network. See [`docs/muse.md`](docs/muse.md).

Each of the six local agents keeps its own state and backs up to its own private git remote
(`hermes-backup.sh` in WSL, `hermes-backup.py` on Windows, `hermes-backup-fifi.py` for the
fifi profile, a nightly job on the VM). `agent-change-brief-collect.sh` turns the week's
commits in the shared backup repository into a brief the agents read before changing
anything.

Three mechanisms do most of the work:

**A scheduler that distinguishes scripts from prompts.** Every job in the four cron tables
carries a `runner`. A `deterministic-script` job has `no_agent: true`: it runs its script
and nothing else, so it makes no model call. That covers eleven of the thirty-eight WSL
Hermes jobs, including both backups, the verifier prefills, the harvest and refill scripts
and the post-update health check. An `agent-prompt` job runs its `instructions` in a
session, and seven of those run a script first that states the verdict in its output, so
the instruction can tell the agent to report one line and stop, or go ahead and do the
work. The cheap half of every job stays deterministic.

**Silence as a signal.** Jobs print nothing when there is nothing to say. The cron treats
empty output as a silent success, so the Telegram channel stays quiet, and the one job that
must always speak (`BRUSH FEFE'S TEETH`) says so explicitly. That convention is what makes a
38-job schedule readable instead of a stream of "nothing happened" messages.

**Pre-tool-call hooks.** Three scripts in [`scripts/hermes/`](scripts/hermes) run before a
tool executes: one enforces a per-turn tool-call ceiling, one moves a stale scratch file
aside so a legitimate write is not refused, and one strips hard-wrapping from delivered
text. The scratch guard ships with an end-to-end proof, `e2e_proof_scratch_guard.py`, which
reproduces the exact blocked write and shows it refused without the hook and landing with
it.

## What changed in the 2026-12-26 refresh

The Muse lane is documented and added to the export, two Hermes skills arrived, the full
InstaBox 5-panel script set is in the tree, and the four cron tables now hold 60 jobs.

**Muse lane.** Muse is the third harness beside Hermes and Pi: the planning, design and
social surface that hands build briefs to Pi and coordinates with the Hermes agents over a
private network. Five generic Muse skills and one checker script arrived with
[`docs/muse.md`](docs/muse.md). `skills/muse-x-post/` gates X posts on paragraph spacing,
length and banned dashes. `skills/muse-pinterest-posts/` pairs a keyword-first title and
honest description with a supplied article link. `skills/muse-threads-management/` sets the
daily Threads cadence, approval rule and learning log. `skills/muse-comment-reply/` keeps
replies short and human. `skills/muse-article-video/` turns a published article into a 60
second vertical video with matching platform versions. `scripts/muse/check_x_post.py` reads
a post on stdin and exits non-zero on oversized posts, missing blank-line paragraphs,
wall-of-text paragraphs or em/en dashes.

**Two new Hermes skills.** `skills/hermes-content-swarm-devto-outline-selection/` picks the
next dev.to outline from keyword-gap, Search Console and Analytics evidence.
`skills/hermes-productivity-windows-desktop-shortcuts/` opens a desktop shortcut or web app
on Windows.

**InstaBox 5-panel scripts complete.** `scripts/instabox/chatbot-run/` now holds all 42
scripts and prompts from the 5-panel automation on the box, not just the three runner files:
the runner (`bots.mjs`), the CDP client (`cdp.mjs`), the panel prompt and cron prompt, the
report builders and email senders, the IMAP send checks, the spelling checks and the
selector probe runners. `scripts/instabox/prep_campaign.py` was refreshed from the box
(the `wakeAgent` gate). Six Fifi scripts (`muse_wake.py` and the five Revenue Path Rescue
workers) and two WSL Pinterest export scripts (`pinterest_export_box.py`,
`pinterest_export_pull_instabox.py`) were also added, along with two Windows panel helper
scripts (`panel_gemini.py`, `panel_local_bots.py`).

**Cron tables: 60 jobs.** The Fifi table is nine jobs, seven `no_agent`: the one-time
toolkit reminder was removed and two `Meta App Wake` jobs (`muse_wake.py` at 17:55 and
17:20) were added. The Windows `PANEL RE-ARM 435PM` job is enabled again, and the panel
launcher instructions now describe the local Gemini backup used when InstaBox is down. The
WSL `SOCIAL MEDIA QUESTIONS - 5PM` instruction now requires appending every post to the
dedup log.

**Quick answers.**

- What was added to the agent-automation-toolkit this week? The Muse lane documentation,
  five Muse skills, the X post checker, two Hermes skills
  (`hermes-content-swarm-devto-outline-selection`, `hermes-productivity-windows-desktop-shortcuts`),
  all 42 InstaBox 5-panel scripts, six Fifi scripts and two WSL Pinterest export scripts.
- How many skills does the repository hold now? 453 skill definitions: 407 Hermes
  (294 active and 113 retired), 28 Pi, 6 Fifi, 7 InstaBox and 5 Muse.
- Did the scheduled jobs change? Yes. The four cron tables now hold 60 jobs across WSL
  Hermes (38), Windows Hermes (10), Fifi (9) and InstaBox Hermes (3).

## What changed in the 2026-12-24 refresh

Four skills arrived since the 2026-12-20 export, one WSL cron job was added and one was
removed, one Windows job was disabled, and five job instructions were revised. The four
cron tables still hold 59 jobs, and no existing skill was replaced.

**Four new Hermes skills.** `skills/hermes-ai-model-release-research/` is the checklist for
answering questions about a newly announced AI model. `skills/hermes-content-swarm-vinny-positions-update/`
updates both position files whenever Vinny adds a view. `skills/hermes-productivity-muse-app/`
launches the Muse app on Windows. `skills/hermes-research-retail-availability-check/`
looks up where a product is in stock or its ship date.

**WSL cron table: one job out, one reminder in.** `Daily Data Files Backup` was removed, and
the one-time `close-the-jars-reminder` (ran 2026-12-20 11:40, disabled since) was added, so
the table stays at 38 jobs with 11 `no_agent` jobs. The `hermes-weekly-backup` job now
delivers to Telegram. Instructions changed on `DAILY Pinterest Posts 5:45PM`, `IronPulse
11am`, `MONEY-MAKING OPPORTUNITY SCREEN - DAILY RUN`, `PINTEREST PERFORMANCE FEEDBACK
LOOP` and `SOCIAL MEDIA QUESTIONS - 5PM`, and on InstaBox's `ARTICLE OUTLINE PANEL - 5
CHATBOTS`.

**Windows Hermes panel failover is live.** `ARTICLE OUTLINE PANEL LAUNCH 440PM` and
`PANEL RE-ARM 435PM` are enabled again, so five of the ten Windows jobs are live: the
nightly backup, the Karma inbox processor, both panel jobs, and `PANEL STALE CLEANUP
1130PM`. When InstaBox returns 503 or cannot be reached, `push_panel_to_instabox.py` stages
the same 3 outlines + selection report in a local `PANEL <date>` folder and `check_outlines.py`
prints `LOCAL_PANEL_READY`. The Windows Hermes agent then runs the 5 chatbots with
`computer_use` on Vinny's already-signed-in Chrome and emails the panel report.

**Quick answers.**

- What was added to the agent-automation-toolkit this week? Four Hermes skills: `hermes-ai-model-release-research`, `hermes-content-swarm-vinny-positions-update`, `hermes-productivity-muse-app` and `hermes-research-retail-availability-check`.
- How many skills does the repository hold now? 446 skill definitions: 405 Hermes
  (292 active and 113 retired), 28 Pi, 6 Fifi and 7 InstaBox.
- Did the scheduled jobs change? The total is still 59 jobs across WSL Hermes (38), Windows
  Hermes (10), Fifi (8) and InstaBox Hermes (3); one WSL job was swapped, one Windows job
  disabled, and no job counts moved.

## What changed in the 2026-12-20 refresh

Two skills and one campaign expansion arrived since the 2026-12-17 export. The four cron
tables are unchanged at 59 jobs, and none of the new files replaced what was already
in the tree.

**LinkedIn post scheduling became a reusable Hermes skill.**
`skills/hermes-content-swarm-linkedin-post-schedule/` is the step-by-step runbook for
scheduling a LinkedIn post from a text file through Comet, Perplexity's Chromium browser,
using computer-use automation from a Hermes agent on Windows. It covers why Chrome cannot
reuse the signed-in Comet profile, opening an isolated Comet window with `--new-window`,
fixing the formatting LinkedIn strips on a plain-text paste (paragraph breaks and bold
headings), setting the date and time in the schedule dialog, and proving the post landed
in the Scheduled tab before closing the window. It is written for agents that automate
LinkedIn posting without touching the user's own browser session.

**The editorial brief skill retired into the archive.**
WSL Hermes moved `phantombyte-editorial-brief` into its archive, so the toolkit now keeps
it as `skills/hermes-archive-phantombyte-editorial-brief/` beside the earlier active copy.
Retired procedures stay in the repo as reference rather than being deleted, which is why
the Hermes total grew by two directories: one active skill and one archived skill.

**Revenue Path Rescue expanded to the entire United States.**
The Pi skill `skills/pi-revenue-path-rescue/` was refreshed with a nationwide scan config.
`config/query.json` now defines bounding boxes for all 50 US states plus the District of
Columbia, ordered by population, instead of six New York-area metros. `scripts/rpr_nightly_scan.py`
reads the state list from `config/query.json` and the category list from
`config/categories.csv`, and sets `MAX_COLLECTS` to the full state-by-category product
instead of a hardcoded 24, so the nightly booking-path scan works across the whole country.

**Quick answers.**

- What was added to the agent-automation-toolkit this week? One new Windows Hermes skill
  (`hermes-content-swarm-linkedin-post-schedule`), one newly archived WSL Hermes skill
  (`hermes-archive-phantombyte-editorial-brief`), and an updated nation-wide Revenue Path
  Rescue scanner in the Pi skill library.
- How many skills does the repository hold now? 442 skill definitions: 401 Hermes
  (288 active and 113 retired), 28 Pi, 6 Fifi and 7 InstaBox.
- Did the scheduled jobs change? No. The four cron tables still hold 59 jobs across WSL
  Hermes (38), Windows Hermes (10), Fifi (8) and InstaBox Hermes (3).

## What changed in the 2026-12-17 refresh

Six skills, one cron job and two Revenue Path Rescue scripts arrived since the 2026-12-13
export, and every scheduled model rebound to the 1214 build. All of it is in the tree, none
of it replaced what was already there.

**Analytics came into the content swarm.**
`hermes-content-swarm-google-search-console` reads what people search and where the site
ranks; `hermes-content-swarm-google-analytics` reads what the click is worth once it lands.
GSC is the pre-click half, GA4 the post-click half, and both feed the outline selection and
keyword research skills.
`hermes-content-swarm-linkedin-article-generator` turns an outline into a LinkedIn long-form
article, the third destination beside the blog and dev.to.

**The agents got model-selector, search-backend and repo-structure procedures.**
`pi-agent-model-selectors` maps every model/provider selector across the four Hermes agents,
the separate `custom_providers` rows, the comment-preserving edit and the read-back that
proves the list landed. `hermes-devops-hermes-web-search-setup` records how a Hermes
web-search backend (Keenable, Brave, Firecrawl, Exa, Parallel) is chosen and keyed.
`hermes-agent-repo-structure` is the rule for deciding repo splits and reusable pieces.

**Revenue Path Rescue outreach moved off direct SMTP.**
`skills/pi-revenue-path-rescue/scripts/rpr_stage_ionos.py` stages each outreach packet into
the IONOS Scheduled folder and reads it back off that folder before calling it staged, so
staging is not a send and nothing leaves until IONOS fires the stored time.
`outreach_ledger.py` keeps a once-per-recipient ledger keyed by address and domain, flushed
after every staged message so a restart cannot queue the same person twice.

**One model across the schedule.** Forty-two jobs rebound to
`deepseek-v4.1-flash:1214-cloud` on `ollama-cloud`: 29 in the WSL Hermes table, 7 in the
Fifi table, 5 in the Windows Hermes table and 1 in the InstaBox table. No job was added or
removed in those four tables except the one-time Fifi reminder.

**Fifi gained a one-time job.** `REMINDER: Update AGENT TOOLKIT On Github` is a `once`
schedule object (ran 2026-12-17 18:30, disabled since) and took the Fifi table to eight
jobs. It is the reminder for this refresh.

## What changed in the 2026-12-13 refresh

Eleven skills, five cron jobs and one campaign arrived since the 2026-12-11 export. All of
it is in the tree, none of it replaced what was already there.

**Fifi the dog's profile became the campaign runner.** Five jobs were added to
[`crons/fifi-cron-jobs.json`](crons/fifi-cron-jobs.json), taking it from two jobs to seven:

| Job | Expression | Runner | What it does |
| --- | --- | --- | --- |
| `RPR NIGHTLY SCAN` | `0 21 * * 0-4` | script | Runs the booking-path scan over the next batch of prospects and writes the findings sheet |
| `RPR OUTREACH SEND` | `30 14 * * 1-5` | script | Sends the staged outreach for the day, weekdays only |
| `RPR CUSTOMER MAIL DRAFTS` | `15 * * * *` | agent | Turns inbound customer replies into drafts, hourly |
| `RPR FREE CHECK REQUESTS` | `0 8 * * 1-5` | script | Pulls free-check form submissions and queues them as scan targets |
| `RPR PAYPAL WATCH` | `0 * * * *` | script | Watches for the payment that turns a free check into the paid repair |

The two older Fifi jobs, `Remote jobs finder` and `fifi-profile-daily-backup`, still run
unchanged. Five of the seven make no model call at all.

**Windows Hermes gained a skill library with an audit trail.**
`hermes-software-development-hermes-skill-library-management` is new: it reads the curator
ledger and the usage counters, reports which skills were loaded and which were never
loaded, and disables the unused ones in a way that is reversible, so a 400-skill library
stops costing load time without anything being thrown away.

**Pi wrote the Revenue Path Rescue procedures.** `pi-revenue-path-rescue` and
`pi-revenue-path-rescue-ops` are the scanner, the findings sheet, the box runner, the
scoring config and the operating rules for the campaign Fifi runs.

**The rest of the new skills:** `hermes-devops-hermes-cron-job-authoring`,
`hermes-devops-hermes-skill-library-admin`, `hermes-devops-paypal-payment-link-builder`,
`hermes-content-swarm-phantombyte-offer-pages`, `hermes-productivity-coding-agent-build-plan`,
`hermes-research-osm-overpass`. Three of those exist because a job broke in a way that only
happens in a 38-job table: authoring a job correctly, administering the library it loads
from, and building a payment link that survives a test transaction.

## Scripts

### Job search pipeline, `scripts/job-search/` (17 scripts)

A staged, resumable pipeline that collects remote AI/automation postings, applies hard
filters, resolves each posting to the employer's own apply page, verifies the posting is
still live *today*, and renders a report. Built because aggregator search endpoints
rate-limit and their "Apply" links point back at themselves.

| Script | What it does |
| --- | --- |
| `collect.py` | Stage 1, pull raw postings from every enabled source into `raw.jsonl` |
| `prefilter.py` | Stage 2, apply hard rules, rank survivors, log a reason for every drop |
| `resolve_employer.py` | Stage 2b, replace aggregator redirects with the direct employer apply URL |
| `verify.py` | Stage 3, fetch each posting's own page and classify live / dead |
| `payfix.py` | Stage 3b, re-open live leads with no pay figure and pull the salary line |
| `pack.py` | Stage 4, compress verified candidates into small packs for model judgement |
| `select.py` | Stage 4b, build a baseline selection so the list never depends on one model pass |
| `topup.py` | Stage 4c, widen supply and re-run the chain when the list lands short of target |
| `report.py` | Stage 5, render the final report from the model's picks |
| `validate_delivery.py` | Refuse delivery when a report does not describe the final verified pool |
| `run.py` | One command that runs collect → prefilter → verify → pack |
| `common.py` | Shared helpers, standard library only |
| `build_resume_profile.py` | Build a machine-readable profile from a resume PDF |
| `build_workable_boards.py` | Cache employer boards to route around Workable's IP rate limit |
| `pull_himalayas_deep.py` | Deep-paginate the Himalayas feed in parallel and dedupe by guid |
| `probe_ats_slugs.py` | Probe Greenhouse / Lever / Ashby slugs in parallel before adding a company |
| `seed_ledger_from_document.py` | Seed the cross-day ledger from a list delivered outside the pipeline |

### Hermes agent home, `scripts/hermes/` (40 scripts)

The scripts in the WSL agent's own `~/.hermes/scripts` directory: the cron workers, the
pre-tool-call hooks, and the operational jobs the schedule calls. These are what the jobs
in [`crons/`](crons) actually run.

| Script | What it does |
| --- | --- |
| `agent-change-brief-collect.sh` | Collects the last 7 days of changes to the shared agent backup repo and emits a diff summary for the other agents to read |
| `agent-memory-tutorial-to-html.py` | Parses the agent-memory tutorial source into HTML for WeasyPrint PDF output |
| `blogwatcher-cleanup.py` | Delete watched articles older than N days straight from the blogwatcher SQLite DB |
| `blogwatcher-cleanup.sh` | Two-phase cleanup: mark old articles read so they cannot be re-imported, then purge past the archival limit |
| `blogwatcher-fetch.py` | Query watched articles by date from the blogwatcher DB, optionally saving them to a file |
| `check_agentmail.py` | Cron gate for the inbox processor: prints unread threads when there is mail, prints nothing when there is not |
| `daily-data-backup.sh` | Mirrors the day's data folder into the private backup repo |
| `daily_outreach_refill.sh` | The outreach data side end to end: clean the sendable list, refill when the pool is short, stage the day's schedule, verify by read-back, print one summary |
| `dir_harvest_instabox.sh` | Runs the partner-directory contact harvest on a cloud box and pulls the results back, so the local 90-minute cron timeout stops being the ceiling |
| `e2e_proof_scratch_guard.py` | End-to-end proof for the scratch-path hook: reproduces the exact blocked write, shows it refused without the hook and landing with it |
| `harvest_clicks.sh` | Pulls click notices into the leads log and rebuilds the clicker groups; idempotent and sends nothing |
| `hermes-backup.sh` | Pushes agent config, skills, cron, memories and kanban to a private git remote |
| `ironpulse_email_2026-09-11.py` | One-off: mails a dated report file as an attachment |
| `launch-desktop.sh` | Launch the desktop app with `--skip-build` instead of repackaging every time |
| `no_hard_wrap_guard.py` | Pre-tool-call hook that strips hard-wrapping from delivered `.txt`/`.md` files |
| `osm_build_reminder.py` | One-shot reminder for a scheduled build session |
| `partner_directory_refill.sh` | Grows the partner/agency pool from agency directories, then pushes new domains through the scan and harvest chain |
| `partner_refill.sh` | Stages the partner batch for a same-day send, sourcing fresh prospects when the pool is short |
| `pinterest_dedup.py` | Hard gate for the Pinterest cron: prints already-pinned titles before writing, and enforces dedup against the planned posts file after |
| `pinterest_export_box.py` | Pulls the Pinterest analytics overview CSV inside InstaBox from the signed-in Chromium over CDP |
| `pinterest_export_pull.py` | Pulls the Pinterest analytics overview CSV from the signed-in Chrome via CDP and writes it into every Downloads directory the performance script scans |
| `pinterest_export_pull_instabox.py` | Resumes the InstaBox machine, runs the box export over CDP and fetches the CSV back to the local Downloads directories |
| `pinterest_prune.py` | Keeps the last N days of Pinterest post files and deletes the rest |
| `pinterest_trends.py` | Pinterest public trend endpoints, no login, no cookies, for the daily Pinterest job |
| `pool_harvest_instabox.sh` | Splits a domain batch across cloud boxes, harvests on each, pulls every slice back and merges once with dedup |
| `refill_check.sh` | Measures the sendable prospect pool and says whether a refill is due, the deterministic half of the refill job |
| `restart-gateway.sh` | Restart the user-level gateway service |
| `sbt-tutorial-to-html.py` | Parses the all-caps tutorial format into HTML for WeasyPrint PDF output |
| `scratch_path_guard.py` | Pre-tool-call hook that moves a stale fixed-path scratch file aside so a legitimate write is not refused |
| `send_pinterest_email.py` | Emails the day's Pinterest file with a sent-marker, so the agent cron and the backstop cron can never double-send |
| `send_social_email.py` | Same idempotent emailer for the social questions file |
| `start-wsl-browser.sh` | Starts the dedicated headless Chromium on a non-default profile that the browser harness connects to over CDP |
| `tensorfeed_filter.py` | Strips recurring unwanted stories from the news feed before any report is written |
| `turn_tool_cap_guard.py` | Pre-tool-call hook that enforces a per-turn tool-call ceiling |
| `update_health_check.py` | Post-update health check that prints nothing when healthy and only speaks when something regressed, so it costs zero tokens |
| `weekday_verifier_prefill.sh` | Spends the weekday's free verifier credits ahead of time and writes the verdict cache, sends no mail |
| `weekend_verifier_prefill.sh` | Same prefill for the weekend credit pool |
| `pinterest_performance.py` | Weekly Pinterest performance ledger: pulls the account's own analytics, rescores topic weights inside fixed bands, prints a report the cron job delivers |
| `reply_lists.sh` | Scans the inbox for replies and opt-outs and routes each address to the right list; silent when there is nothing new |
| `x-algorithm-update-check.sh` | Watches a third-party repo for new commits and releases, silent when nothing moved |

### Windows Hermes agent, `scripts/windows-hermes/` (12 scripts)

The Windows-native twin of the WSL agent, run by the Windows Hermes scheduler:

| Script | What it does |
| --- | --- |
| `check_agentmail.py` | Cron gate for the inbox processor (Karma's mailbox): prints unread threads when there is mail, prints nothing when there is not |
| `check_outlines.py` | Gate for the article-outline panel job: reports outline state, box state, or `LOCAL_PANEL_READY` when InstaBox failed and the panel runs on Windows |
| `clear_stale_outlines.py` | Clears stale PANEL folders; skips the InstaBox VM silently when it is down and cleans local Windows PANEL folders too |
| `panel_gemini.py` | Gemini-only local panel fallback: copies the panel question plus the three outlines to the Windows clipboard, and saves the clipboard answer to a file |
| `panel_local_bots.py` | Scripted 5-bot panel for the local fallback path, driving its own Chrome profile over CDP and writing one `.md` per bot plus `status.json` |
| `panel_rearm.py` | Re-arms the panel polling window so a failed step cannot leave the panel dead until the next day |
| `push_panel_to_instabox.py` | Pushes the panel to the InstaBox VM; if the box API/exec/upload/trigger fails it stages the same panel locally with `mode: local` and the `computer_use` runner |
| `format_keyword_report.py` | Builds the keyword report body from a research JSON file so the wording does not drift between runs |
| `hermes-backup.py` | Nightly backup of the Windows Hermes home to a private git remote |
| `repair-venv.cmd` | Rebuilds the Windows agent's virtual environment after a half-finished update leaves it on a stale ABI |
| `set-chrome-default.py` | Registers the browser profile the automation uses as the default handler for its launch |
| `take-owner-userchoice.ps1` | Takes ownership back from a user-choice prompt that blocks an unattended installer |

### InstaBox Hermes agent, `scripts/instabox/` (2 scripts + 42 panel runner files)

Run on the InstaBox cloud VM, referenced by its cron table:

| Script | What it does |
| --- | --- |
| `prep_campaign.py` | Gate and launcher for the article-outline panel cron: detects the folder on the box desktop, launches or resumes the bot run, prints a one-line status |
| `disk_stale_cleanup.py` | Reclaims disk on the VM: pip and npm caches and stale Playwright builds, silent unless it frees enough to matter |
| `chatbot-run/bots.mjs` | Runs the 5-bot outline panel (gemini, chatgpt, grok, muse, deepseek) through the logged-in Chrome profile and writes one `.md` per bot plus `status.json` |
| `chatbot-run/cdp.mjs` | Minimal Chrome DevTools Protocol client used by `bots.mjs` |
| `chatbot-run/panel_prompt.txt` | Prompt sent to each of the 5 bots with the 3 outlines attached |
| `chatbot-run/box_panel_prompt.txt` | Full cron prompt for the InstaBox panel job: reads the gate output, launches or reports the run and emails the results |
| `chatbot-run/body_agent3.txt` / `email2_body.txt` / `verdict_body.txt` | Email bodies and the panel verdict text used by the report senders |
| `chatbot-run/build_panel_report.py` / `make_panel_report.py` / `make_panel_report_20261102.py` / `make_panel_report_20261105.py` / `make_report_20261204.py` / `make_report_20261209.py` | Panel report builders: combine the bot answers into the dated report and verdict |
| `chatbot-run/send_panel_emails.py` / `send_panel_emails_20261102.py` | SMTP senders for the panel report and the follow-up email |
| `chatbot-run/mailcheck.py` / `sentcheck.py` | IMAP checks that the panel mail arrived and was sent |
| `chatbot-run/check_spelling.py` / `check_spelling_0909.py` / `spellcheck.py` | Spelling checks over the panel output |
| `chatbot-run/tgtest.py` | Telegram send probe for the panel job |
| `chatbot-run/dbg.mjs`, `ds.mjs`, `fix.mjs`, `g2.mjs`-`g5.mjs`, `gprobe.mjs`, `peek.mjs`, `probe.mjs`, `probe2.mjs`, `probe_gemini.mjs`-`probe_gemini4.mjs`, `t2.mjs`-`t4.mjs`, `test-deepseek-sso.mjs`, `test-sites.mjs`, `think.mjs` | CDP selector probes and one-off runners used to build and repair the panel automation |

The Windows failover deliberately does not use the CDP path above: it drives the user's
already-signed-in Chrome through `computer_use` because Chrome 136+ refuses remote debugging
on the default profile and copying the profile loses its App-Bound-encrypted cookies.

### Fifi profile, `scripts/fifi/` (7 scripts)

| Script | What it does |
| --- | --- |
| `hermes-backup-fifi.py` | Nightly backup of the `fifi` Hermes profile to its own private git remote; refuses to run against any other home |
| `muse_wake.py` | Wakes the Muse desktop app (launch, restore, 1px mouse nudge) so its cloud presence reports engaged; silent on success |
| `rpr_ionos_customer_mail.py` | Reads Revenue Path Rescue customer mail from the hello mailbox and saves the agent's reply into the IONOS Drafts folder; never sends |
| `rpr_nightly_scan.py` | Nightly booking-path scan: refills the prospect pool when empty, scans the next batch and writes the findings sheet |
| `rpr_outreach_send.py` | Stages the day's outreach packets into the IONOS Scheduled folder and reads them back before reporting |
| `rpr_paypal_watch.py` | Hourly PayPal payment watcher, deduplicated by Message-ID; silent when nothing is new |
| `rpr_requests_check.py` | Runs the public pre-check on each new free-check request and prints what was measured |

### Muse lane, `scripts/muse/` (1 script)

| Script | What it does |
| --- | --- |
| `check_x_post.py` | Gate for X posts: reads post text on stdin, fails on over 280 characters, no blank-line paragraphs, a wall-of-text paragraph over 200 characters or an em/en dash, prints PASS with counts |

### Email operations, `scripts/email-ops/` (3 scripts)

| Script | What it does |
| --- | --- |
| `email_guard.py` | Pre-send recipient gate: suppression list, role prefixes, disposable/free-mail domains, bad syntax, optional MX and SMTP `RCPT` probe |
| `imap_readback.py` | Proves a send landed: searches the inbox by subject and compares the decoded attachment length to the file on disk |
| `verify_forward.py` | Verifies a forwarding rule actually delivers to the destination mailbox |

### RSS / feed intelligence, `scripts/rss-intelligence/` (9 scripts)

A SQLite-backed watcher for RSS and Atom feeds, split into one script per operation so an
agent can call exactly one step.

| Script | What it does |
| --- | --- |
| `db_init.py` | Create or migrate the database (idempotent) |
| `feed_scan.py` | Fetch and ingest new articles from one feed or all of them |
| `feed_add.py` / `feed_remove.py` | Manage the watchlist |
| `feed_list.py` | List feeds, unread articles, or export as JSON |
| `feed_mark_read.py` | Mark read by article, by feed, or everything |
| `opml_import.py` / `opml_export.py` | OPML round-trip so the watchlist is portable |
| `n8n_backup.py` | Push feeds and articles to n8n webhooks (credentials from env only) |

### Content pipeline, `scripts/content-pipeline/` (5 scripts)

| Script | What it does |
| --- | --- |
| `phantombyte_site_scan.py` | Scan a published site for outline/overlap checks before commissioning a new article |
| `kw_run.py` | Single-call driver for a keyword research run (removes per-phase round trips) |
| `check_tier_completeness.py` | Gate a keyword report: every measured term must appear in the tier list, not just the prose |
| `screenshot_mockups.py` | Batch-screenshot HTML mockups with Playwright |
| `verify-social-posts.py` | Verify social copy against per-platform limits before publishing |

### DevOps, `scripts/devops/` (6 scripts)

| Script | What it does |
| --- | --- |
| `hermes-backup.py` | Nightly backup of an agent home to a private git remote, pure Python, non-prompting |
| `verify_provider_model.py` | Proves a custom provider entry and one of its models are live the way the picker reads them |
| `probe_provider_rows.py` | Prints the provider rows the model picker builds, with model counts and membership checks |
| `fix-after-update.sh` | Repairs the Python environment and desktop build after a half-finished self-update |
| `reapply-update-fix.py` | Re-applies the self-lock fix for the launcher executable after an update |
| `prevent-secret-leak.sh` | Pre-commit scanner for API keys, tokens and blocked credential files |

### Document generation, `scripts/doc-generation/` (4 scripts)

Format parsers that turn structured plain text into HTML ready for WeasyPrint PDF output:
`plain-text-to-html.py`, `guide-to-html.py`, `blueprint-to-html.py` and
`cron-tutorial-to-html.py`.

### Agent tooling, `scripts/ollama/`, `scripts/telegram/`, `scripts/github/`, `scripts/productivity/`

| Script | What it does |
| --- | --- |
| `sync-ollama-models.py` | Reconciles the agent's model registry with what the local Ollama server actually serves |
| `silent-telegram-activity-patch.mjs` | Patch so tool/thinking activity reaches Telegram silently, one notification per turn instead of one per step |
| `silent-telegram-activity-test.mjs` | Functional test for that patch, driving the real runtime with a fake transport |
| `find-latest-rc.py` | Latest stable release plus latest release candidate (including tag-only RCs) |
| `gh-env.sh` | Detects the available GitHub auth path in a shell |
| `git-public-push-guard.sh` | Global pre-push guard: refuses a push to a public remote until the tree has been scanned for credentials |
| `safe-repo-create.sh` | Creates a repository private first and only flips visibility after the scan passes |
| `linear_api.py` | Linear GraphQL CLI, standard library only |

### Web, data collection and DNS

| Script | What it does |
| --- | --- |
| `web/recover_page.py` | Recovery ladder for blocked / paywalled / WAF'd pages: Wayback → archive.today → reader service, each result labelled with its provenance |
| `web/trends_api_extract.js` | Extracts data from Google Trends' internal API from inside a browser tab |
| `geo/find_nearby.py` | Places lookup over OpenStreetMap (Overpass + Nominatim), no API keys |
| `media/fetch_transcript.py` | YouTube transcript to structured JSON |
| `social/reddit.py` | Reddit reading client for research runs |
| `dns-ops/ionos_dns.py` | Record management against the IONOS hosting API. Dry-run by default, automatic backup before every write, `--apply` required to change anything |
| `seo-audit/offer_page_check.py` | Audits a landing page's SEO/GEO head block, contact-form wiring and sitemap/`llms.txt` presence; can submit to IndexNow. Exits non-zero on any failure so it works as a gate |
| `page-builder/build-guide.py` | Generates a guide/product page from a saved template, or fetches a live URL and rebuilds it with new content |

## Scheduled jobs, `crons/`

[`crons/hermes-cron-jobs.json`](crons/hermes-cron-jobs.json) is the WSL Hermes job table, exported
with credentials and delivery targets removed: name, expression, enabled state, runner
type, model, provider, preloaded skills and the full instruction. Three more tables ship
alongside it: `windows-hermes-cron-jobs.json` (10 jobs), `fifi-cron-jobs.json` (9 jobs) and
`instabox-cron-jobs.json` (3 jobs), same format, one per agent.
[`crons/README.md`](crons/README.md) documents every field and lists what each job runs.

| Job | Expression | Runner |
| --- | --- | --- |
| `30 AI NEWS STORIES DEDUP DAILY DATA FILE` | `0 16 * * *` | agent |
| `8AM TENSORFEED REPORT` | `0 8 * * *` | agent |
| `BLOGWATCHER REPORT 30+` | `1 15 * * *` | agent |
| `BRUSH FEFE'S TEETH` | `30 10 * * *` | agent |
| `CLICK HARVEST` | `0 20 * * *` | script |
| `Check For the latest Ollama version` | `0 21 * * *` | agent |
| `Check scrapling and rotunda` | `0 21 * * 5` | agent |
| `DAILY OUTREACH REFILL` | `0 0 * * 1-5` | agent |
| `DAILY Pinterest Posts 5:45PM` | `45 17 * * *` | agent |
| `close-the-jars-reminder` | once at 2026-12-20 11:40 | agent |
| `Delete Daily Data Files` | `30 3 * * *` | agent |
| `EMAIL TASK PROCESSOR (Frank/15min)` | `*/15 * * * *` | agent |
| `Hermes Update Health Check` | `0 2 * * *` | script |
| `INSTABOX POOL HARVEST` | `0 20 * * *` | script |
| `IronPulse 11am` | `0 11 * * *` | agent |
| `MONEY IDEAS DEEP DIVE (MONDAY)` | `30 18 * * 1` | agent |
| `MONEY IDEAS REGISTRY REVIEW (FRIDAY)` | `30 18 * * 5` | agent |
| `MONEY-MAKING OPPORTUNITY SCREEN - DAILY RUN` | `0 18 * * *` | agent |
| `Ollama version check AM edition` | `0 9 * * *` | agent |
| `PARTNER DIRECTORY REFILL` | `0 4,7 * * *` | script |
| `PARTNER OUTREACH REFILL` | `30 9 * * 1-5` | script |
| `PRLog.org FREE press release - MONTHLY` | `31 16 7 * *` | agent |
| `PROSPECT POOL REFILL` | `0 21 * * 0-4` | agent |
| `PINTEREST PERFORMANCE FEEDBACK LOOP` | `30 12 * * 0` | agent |
| `PRUNE STALE PINTEREST POSTS` | `0 4 * * *` | script |
| `Pinterest Email Backstop` | `55 17 * * *` | script |
| `REMINDER ONLY - UPLOAD PRESS RELEASE - MONTHLY` | `1 18 7 * *` | agent |
| `REPLY LIST FILER` | `15 22 * * *` | agent |
| `SOCIAL MEDIA QUESTIONS - 5PM` | `50 16 * * *` | agent |
| `Social Media Questions Email Backstop` | `0 17 * * *` | script |
| `TUTORIAL IDEAS USING THE DATA` | `0 22 * * *` | agent |
| `Three Outlines For Articles` | `45 16 * * *` | agent |
| `WEEKDAY VERIFIER PREFILL` | `0 10 * * 1-5` | script |
| `WEEKEND VERIFIER PREFILL` | `0 10 * * 0,6` | script |
| `WEEKLY AI NEWS STORIES` | `30 14 * * 0` | agent |
| `Weekly Agent Change Briefs` | `0 5 * * 0,2,4,6` | agent |
| `hermes-weekly-backup` | `0 3 * * 0,1,2,3,4,5,6` | script |
| `x-algorithm repo update watcher` | `15 8 * * 0,3,6` | agent |

`script` runs with no model attached; `agent` runs the instruction in a session with the
listed skills preloaded. Three jobs here are disabled and kept for reference:
`close-the-jars-reminder`, `TUTORIAL IDEAS USING THE DATA` and `Weekly Agent Change Briefs`. The other three agents
get the same treatment in their own tables; see [`crons/README.md`](crons/README.md).

## Skills, `skills/`

453 skill definitions. A skill is what an agent loads before doing that class of work:
preconditions, procedure, the exact commands, and the pitfalls already paid for, plus
whatever `references/`, `scripts/` and `templates/` the work needs.

| Prefix | Count | What it covers |
| --- | --- | --- |
| `hermes-` | 294 | Active procedures shared by the four Hermes agents |
| `hermes-archive-` | 113 | Retired procedures kept as reference rather than deleted |
| `pi-` | 28 | Pi agent procedures: site deploys, repo maintenance, model selectors, the Revenue Path Rescue scanner, this toolkit's own pipeline |
| `fifi-` | 6 | The fifi Hermes profile: model evaluation, job-board scanning, Pinterest trends, link picking |
| `instabox-` | 7 | The InstaBox Hermes agent: Pi orchestration, PDF handling, disk hygiene, reviews, digests |
| `muse-` | 5 | Muse lane procedures: X posts, Pinterest posts, Threads management, comment replies, article video |

Largest groups: `content-swarm` (53) and `mlops` (47): the article pipeline from outline
selection to publication, distribution, keyword research, offer pages, Search Console and
Analytics reads, LinkedIn long-form articles and platform-specific copy; `devops` (33),
installation, config, backup, desktop app, containers, model routing, cron authoring,
skill-library administration, web-search backends; `research` (25);
`productivity` (21); `behavioral` (15), the verification rules the agent applies to itself;
`hermes` (14) and `agent-repo-structure` (1), the agent configuring its own install and
deciding repo splits; `creative` (13);
`autonomous-ai-agents` (10); `software-development` (10), debugging, planning, TDD, code
review, subagent workflows, skill-library management; `email` (9); `prospecting` (7).

## Sanitisation

This repository is a cleaned export of a live machine. Removed or replaced before
publishing:

- API keys, bot tokens, IndexNow and CMS tokens, OAuth secrets and private keys, every
  script reads credentials from environment variables or a local secrets file that is not
  here
- the IONOS SMTP password, which really did sit in this repository once. It is replaced by
  the string `this-was-my-smtp-password-and-then-i-made-the-repo-public`, which is not a
  password and is not a hint
- personal mailboxes and third-party addresses (replaced with `[REDACTED_EMAIL]` or
  `user@example.com`), phone numbers and chat IDs
- home-directory paths and usernames (`/home/…` and `C:\Users\…` replaced with `~` and
  `C:\Users\<user>`)
- agent state and auth files: `auth.json`, `trust.json`, `settings.json`, `models.json`,
  session stores, model and provider keys
- vendored third-party skill packs (document/office format skills), not my work, omitted

The credential tooling is included rather than hidden: `scripts/github/git-public-push-guard.sh`,
`scripts/github/safe-repo-create.sh` and `scripts/devops/prevent-secret-leak.sh` are the
scanners and guards that now stand between this repository and another leak.

## License

MIT, see [LICENSE](LICENSE).
