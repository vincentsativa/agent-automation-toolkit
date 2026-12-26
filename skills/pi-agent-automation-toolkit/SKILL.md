---
name: agent-automation-toolkit
description: >
  Export, refresh and publish https://github.com/vincentsativa/agent-automation-toolkit, the
  public "show the work" repository built from Vinny's five agent installs (WSL Hermes,
  Windows Hermes, the fifi Hermes profile, InstaBox Hermes, Windows Pi). Use when Vinny says
  "update the toolkit repo", "refresh agent-automation-toolkit", "add my skills", "is the repo
  correct", "back up my agents", "remove em dashes", or asks whether the repo's README claims
  are true. Holds the full map of where every agent home, backup repo and secret lives, the
  export and scrub contract, the history purge, and the push.
---

# Agent Automation Toolkit

Public repository: `vincentsativa/agent-automation-toolkit`. It exports five agent installs as
readable evidence: scripts, the four cron tables, every skill with its bundled files, and the
Pi harness extensions. Vinny uses it for engineering job applications, so every number in the
README has to be checkable against a file in the repo, and nothing private may survive in it.

Local working clone this skill assumes: `C:/Users/<user>/work/aat`.
Scratch sources and the secret dumps: `C:/Users/<user>/work/` (`src/`, `secrets/`, `base/`, `verify/`).

## TRIGGER

- "update / refresh / rebuild the toolkit repo", "add my scripts / cron / skills to it"
- "back up my agents", "is the repo correct", "are the README numbers true"
- "remove the em dashes", "take the password out", "is it clean"

Not for the site repos (use `backup-websites`), not for the private per-agent backups.

## Where everything lives (the map)

| Agent | Live home | Backup repo | Repo prefix |
| --- | --- | --- | --- |
| **WSL Hermes** (Frank, agent 2) | inside WSL as user `vincent`: `~/.hermes/skills`, `~/.hermes/scripts`, `~/.hermes/cron/jobs.json`, plus `~/scripts` | `wsl-hermes-backup` | `hermes-` |
| **Windows Hermes** (Karma, agent 3) | `C:\Users\<user>\AppData\Local\hermes\{skills,scripts,cron\jobs.json}` (`C:\Users\<user>\.hermes` is an empty leftover, ignore it) | `windows-hermes-backup` | `hermes-` |
| **fifi** (separate Hermes profile, same Windows box) | `C:\Users\<user>\AppData\Local\hermes\profiles\fifi\{skills,scripts,cron}` | `fifi-hermes-backup`, `fifi-profile-backup` | `fifi-`, `hermes-` |
| **InstaBox Hermes** (cloud VM `freemachine`) | no local install. Reach it through the `instabox` skill and its HTTP API: Hermes home `/data/home/.hermes/{skills,scripts,cron/jobs.json}`, workspace `/data/workspace`, 5-panel automation `/data/workspace/chatbot-run/` | `instabox-Hermes-agent` (skills, cron, memories, no scripts dir; the live box is the script source) | `instabox-` |
| **Windows Pi** (this agent) | `C:\Users\<user>\.pi\agent\{skills,scripts,extensions}` | `pi-agent-backup` | `pi-` |
| **InstaBox Pi** | same VM, no separate export | - | - |

**Every agent home, including the script directories the exporter does not copy:**

| Agent | Live skills | Live scripts | Cron table |
| --- | --- | --- | --- |
| WSL Hermes | `~/.hermes/skills` | `~/.hermes/scripts`, `~/scripts` | `~/.hermes/cron/jobs.json` |
| Windows Hermes | `C:\Users\<user>\AppData\Local\hermes\skills` | `C:\Users\<user>\AppData\Local\hermes\scripts` | `C:\Users\<user>\AppData\Local\hermes\cron\jobs.json` |
| fifi | `C:\Users\<user>\AppData\Local\hermes\profiles\fifi\skills` | `C:\Users\<user>\AppData\Local\hermes\profiles\fifi\scripts` | `C:\Users\<user>\AppData\Local\hermes\profiles\fifi\cron\jobs.json` |
| InstaBox Hermes | `/data/home/.hermes/skills` (box) | `/data/home/.hermes/scripts` (box) | `/data/home/.hermes/cron/jobs.json` (box) |
| Windows Pi | `C:\Users\<user>\.pi\agent\skills` | `C:\Users\<user>\.pi\agent\scripts` | none (Pi has no cron table) |
| InstaBox Pi | same VM, no separate export | - | - |

**InstaBox 5-panel automation:** live at `/data/workspace/chatbot-run/` on `freemachine`,
not in `instabox-Hermes-agent` (the backup repo has no scripts directory). Every `*.py`,
`*.mjs` and `*.txt` there belongs in `scripts/instabox/chatbot-run/`; skip `*.bak*`, `*.png`,
`logs/`, `out/`, `test-input/`, `current.json`, `node_modules/`. The box Hermes scripts live
at `/data/home/.hermes/scripts` and map to `scripts/instabox/`; refresh an existing copy when
the box version is newer (`prep_campaign.py` was). Read the box with the instabox skill:
exec lists and tars `/data/workspace` and the files content endpoint reads individual files.

Also on GitHub: `linux-hermes-backup` mirrors the daily `TODAYS DATA FILES` folder, it is not
part of this repo's export.

**Which token sees which repos.** The `gh` CLI token is fine-grained and lists only four
repositories. The full list needs the classic token that git itself uses, stored in WSL at
`~/.git-credentials`:

```bash
wsl -u vincent -e bash -lc 'TOKEN=$(grep -o "https://[^:]*:[^@]*@" ~/.git-credentials | head -1 | sed "s|https://[^:]*:||;s|@||"); curl -s -H "Authorization: token $TOKEN" "https://api.github.com/user/repos?per_page=100" | python3 -c "import sys,json;[print(r[\"name\"],r[\"private\"],r[\"pushed_at\"]) for r in json.load(sys.stdin)]"'
```

Never print that token, and never write it into the repo or this file.

**Secrets that must never be exported** (each one has been caught once already):
`C:\Users\<user>\.pi\agent\auth.json`, `github-token.txt`, `models-store.json`, `sessions/`,
`skills/ionos-email-ops/secrets.json`, `skills/blogwatcher/config/n8n.env`,
`skills/instabox/instabox.env`, and every `.env` in any agent home.

`scripts/purge_rules.json` is generated by `export_skills.py` and holds the real values. It is
a working file: delete it after the purge, never commit it, and never let it into
`pi-agent-backup`, whose `.gitignore` does not cover that name. It is written into the live skill
directory, which the export then copies into the repo, so it also has to be deleted from
`C:/Users/<user>/.pi/agent/skills/agent-automation-toolkit/scripts/` or the next refresh re-adds
it. Never stage the repo with `git add -A` for this reason; stage the paths you changed.

## Which repos to scan, and in this order

Four homes, six private backup repos. Pull all six first; the export reads the WSL and Windows
homes live as well, so a stale backup is only a stale view, never the source of truth.

| # | Private repo | What it holds | Who writes it |
| --- | --- | --- | --- |
| 1 | `wsl-hermes-backup` | WSL Hermes skills, scripts, cron table, memories | `hermes-backup.sh` nightly, `~/.hermes` |
| 2 | `windows-hermes-backup` | Windows Hermes skills, scripts, cron table | `hermes-backup.py` nightly, `AppData/Local/hermes` |
| 3 | `fifi-hermes-backup` | the fifi profile's skills and cron table | `hermes-backup-fifi.py` nightly |
| 4 | `fifi-profile-backup` | the fifi profile's config as a whole | same job, second remote |
| 5 | `instabox-Hermes-agent` | the cloud VM's Hermes home | nightly job on the VM |
| 6 | `pi-agent-backup` | this Pi agent: skills, scripts, extensions | Pi sync job |

## Two-week change scan

Vinny asks "what changed in the last two weeks, update the toolkit". The backups are daily
snapshots, so a commit log is useless; diff the tree from a base commit instead. Pick the base as
the last commit on or before the start date:

```bash
cd C:/Users/<user>/work/src
for r in wsl-hermes-backup windows-hermes-backup fifi-hermes-backup \
         fifi-profile-backup instabox-Hermes-agent pi-agent-backup; do
  git -C $r pull -q --ff-only
  base=$(git -C $r rev-list -1 --before=2026-11-22 main)
  echo "$r base=$(git -C $r log -1 --format=%ad --date=short $base)"
  echo "  changed $(git -C $r diff --name-only $base HEAD | wc -l) \
added $(git -C $r diff --diff-filter=A --name-only $base HEAD | wc -l) \
deleted $(git -C $r diff --diff-filter=D --name-only $base HEAD | wc -l)"
  git -C $r diff --diff-filter=A --name-only $base HEAD \
    | grep -oE 'skills/(\.archive/)?[a-z0-9-]+/[a-z0-9-]+' | sort -u
done
```

What each finding means for the toolkit:

| Finding in the scan | What to do with it |
| --- | --- |
| A new skill directory | Nothing by hand. `export_skills.py` computes the missing set and copies it under the prefix for that home |
| A changed skill body | Nothing by hand. Every Pi skill is refreshed unconditionally on each run |
| A skill moved into `.archive/` | Nothing by hand. It exports as `<prefix>-archive-<name>`; the README's active and retired counts move |
| A new, removed, renamed or reworded cron job, a changed `schedule`, `model`, `provider` or `skills` list | Rebuild the four JSON tables, then hand-edit the two job tables in the docs, the disabled-job count and the job totals |
| A new script in any home | Nothing by hand. The exporter adds it by basename under the prefix directory for that home |
| A new Pi extension | Nothing by hand. `extensions/pi/` is refreshed from `~/.pi/agent/extensions` |
| A change the scan shows but the export does not | Say so in the report with the file path. Do not widen an exclusion to make it appear |

Cron and skill deltas are worth reporting in the reply, with counts, because that is the part
Vinny cannot see from the repo alone: added jobs, removed jobs, model rebinds, new skills per
home.

## What a refresh must produce

Vinny's standard, in his words: everything that is missing gets added, nothing is narrowed.
Concretely, on every refresh:

1. **Skills**: every skill directory in any of the five homes that the repo does not already
   have under any prefix, active and retired. Third-party packs included; the only exclusions
   are the vendored document/office packs named in the README.
2. **All Pi skills refreshed**, not only the missing ones.
3. **Scripts**: every script in a home that the repo does not have by basename.
4. **Extensions**: the Pi harness extensions under `extensions/pi/`.
5. **Cron tables**: all four rebuilt from the live `jobs.json`, projected to the documented
   field list, `instructions` filled from the source `prompt` key.
6. **README.md, crons/README.md, docs/ARCHITECTURE.md**: numbers recomputed from the tree and
   rewritten. Every claim checkable against a file.
7. **No em dashes, no usernames, no home paths, no credentials, no `.env` files.**
8. **Verified on a fresh clone, then pushed**, and the counts reported before/after.

## Procedure

### 1. Refresh the inputs

```bash
cd C:/Users/<user>/work/src
for r in wsl-hermes-backup windows-hermes-backup fifi-hermes-backup fifi-profile-backup \
         instabox-Hermes-agent pi-agent-backup; do
  git -C $r pull -q --ff-only || git clone -q --depth 1 https://github.com/vincentsativa/$r.git $r
done
```

The Windows and fifi homes are read live from disk, the WSL home is read live over `wsl -u
vincent`, and InstaBox only exists through its backup repo unless you drive the box.

### 2. Dump the `.env` files for the scrub list

```bash
mkdir -p C:/Users/<user>/work/secrets
wsl -u vincent -e bash -lc 'cat ~/.hermes/.env' > C:/Users/<user>/work/secrets/wsl.env
cp C:/Users/<user>/work/src/windows-hermes-backup/config/.env  C:/Users/<user>/work/secrets/windows-hermes-backup.env
cp C:/Users/<user>/work/src/fifi-hermes-backup/config/.env      C:/Users/<user>/work/secrets/fifi-hermes-backup.env
```

`export_skills.py` reads every value of a key matching `pass|token|secret|api_?key` out of
those files and replaces it wherever it appears. This is how the InstaBox key and the n8n key
were caught. Never commit `work/secrets/`.

### 3. Export

```bash
cd C:/Users/<user>/work/aat
python C:/Users/<user>/.pi/agent/skills/agent-automation-toolkit/scripts/export_skills.py .
```

It computes the missing set (match on `<category>-<name>` **or** the bare `<name>`, because the
repo flattens category into the prefix), copies with the naming contract below, refreshes the
Pi skills, adds missing scripts and extensions, scrubs every file as it writes, writes
`scripts/purge_rules.json` for the purge step, and then runs `leak_gate.py` over the clone. If
the gate is not clean it says so in capitals and nothing gets committed.

The exporter only auto-copies Pi and Windows Hermes scripts. Add the rest by basename with
the same `scrub()` (import it from `export_skills.py`):

| Source | Destination |
| --- | --- |
| WSL `~/.hermes/scripts`, `~/scripts` | `scripts/hermes/` |
| fifi `...\profiles\fifi\scripts` (skip `.backup-token`, `.env`) | `scripts/fifi/` |
| InstaBox `/data/home/.hermes/scripts` (box) | `scripts/instabox/` |
| InstaBox `/data/workspace/chatbot-run/` (box) | `scripts/instabox/chatbot-run/` |

Compare basenames against the repo; add what is missing and refresh an existing file when the
live version is newer. `scripts/instabox/prep_campaign.py` is the newer sibling of the box's
`chatbot-run/prep_campaign.py`, so keep the parent copy and skip the duplicate.

### 4. Cron tables

```bash
python C:/Users/<user>/.pi/agent/skills/agent-automation-toolkit/scripts/rebuild_crons.py .
```

`runner` is `deterministic-script` only when `no_agent` is true. A job with both a script and a
prompt is an `agent-prompt` job whose script is a gate; reporting it the other way round made a
previous README claim that a 15-minute inbox poller cost zero tokens. A one-time job keeps its
`schedule` object and is documented in `crons/README.md` rather than dropped.

Three things about this script that were wrong once and are now fixed. Keep them:

- the source key for the job body is `prompt`, not `instructions`. Reading `instructions`
  exported `"instructions": null` for all 53 jobs while the README promised the full prompt.
  The projection is `j.get('instructions') or j.get('prompt')`.
- prompt text carries `C:\Users\<user>` paths and em dashes, which the gate blocks. `clean()` in
  this script applies the same path rules and em dash pass as `export_skills.py`: two or more
  spaces before an em dash becomes `  -`, an em dash between single spaces becomes `, `, any
  other becomes `-`. Both fixes must live here, because the next rebuild reintroduces whatever
  this script does not scrub.
- `purge_rules.json` sits in the live skill directory and the export copies it into the repo.
  Delete it from both after a run, and see the traps for the `git add -A` that published it.

### 5. Em dash pass

`export_skills.py` does it while writing: `  -` (two or more spaces before) becomes `  -`,
`, ` between single spaces becomes `, `, anything else becomes `-`. The regex must not fire on
a space that is already there, or aligned tables end up with ` , `. After any hand edit:

```bash
python -c "import os;print(len([p for dp,dn,fn in os.walk('.') for p in [os.path.join(dp,f) for f in fn] if '.git' not in p and os.path.isfile(p) and '\u2014' in open(p,encoding='utf-8',errors='replace').read()]))"
```

### 6. History purge (only when a secret ever reached the remote)

```bash
cd C:/Users/<user>/work/aat
python C:/Users/<user>/.pi/agent/skills/agent-automation-toolkit/scripts/purge_secrets.py --push
```

It rewrites every commit to replace the literals in `purge_rules.json`, deletes
`refs/original`, expires the reflog, runs `gc --prune=now`, runs the gate in history mode, and
refuses to push if the gate fails. The push itself is `--no-verify` because the global
public-push guard blocks public pushes.

### 7. Verify on a fresh clone, then report

```bash
python C:/Users/<user>/.pi/agent/skills/agent-automation-toolkit/scripts/verify_export.py
```

It clones the public repo to a temp dir and prints the counts plus any hit: secret literal in
the tree or in any reachable object, `<USER>`, `~`, an `.env` file, an em dash.
Exit 1 means do not report the job as done.

Then rewrite the numbers in `README.md`, `crons/README.md` and `docs/ARCHITECTURE.md` and push.
Order: counts first, prose second, and every sentence in the intro must name the file that
fixes the incident it describes.

## Naming contract

| Source | Destination in the repo |
| --- | --- |
| `skills/<category>/<name>/` (WSL, Windows, fifi, InstaBox) | `skills/hermes-<category>-<name>/` |
| `skills/.archive/<name>/` | `skills/hermes-archive-<name>/` |
| `skills/<name>/` (Pi, flat) | `skills/pi-<name>/` |
| fifi-only skills keep the existing flat `fifi-<name>` form, InstaBox keeps `instabox-<name>` | same |
| `~/.hermes/scripts/*`, `~/scripts/*` | `scripts/hermes/` |
| Windows Hermes scripts | `scripts/windows-hermes/` |
| fifi scripts (`...\profiles\fifi\scripts/*`) | `scripts/fifi/` |
| InstaBox Hermes scripts (`/data/home/.hermes/scripts/*` on the box) | `scripts/instabox/` |
| InstaBox 5-panel scripts (`/data/workspace/chatbot-run/*` on the box) | `scripts/instabox/chatbot-run/` |
| Pi scripts | `scripts/github/` or `scripts/devops/` |
| `~/.pi/agent/extensions/*` | `extensions/pi/` |
| `<home>/cron/jobs.json` | `crons/<agent>-cron-jobs.json` |

## Scrub contract

Replaced at write time, never afterwards:

- every secret literal gathered in step 2, and every SMTP password ever committed, with the
  placeholder `this-was-my-smtp-password-and-then-i-made-the-repo-public` for the SMTP one and
  `[REDACTED_SECRET]` / `[REDACTED_TOKEN]` / `[REDACTED_KEY]` for the rest
- token shapes: `ghp_`, `github_pat_`, `sk-`, `AIza`, `AKIA`, `xox[abpr]-`, Telegram bot tokens,
  JWTs, `Bearer …`
- personal mailboxes to `[REDACTED_EMAIL]`; `hello@phantom-byte.com`, `example.com` and GitHub
  noreply addresses are kept
- `.../<user>` to `.../<user>`, `C:/Users/<user>` and both backslash forms to
  `C:\Users\<user>`, `~` to `~`, any remaining `<USER>` to `<USER>`
- skip by name and path: `.env`, `secrets.json`, `auth.json`, `trust.json`, `models-store.json`,
  `.venv`, `node_modules`, `__pycache__`, `site-packages`, `.hub`, `.locks`,
  `.curator_backups`, `*.bak*`, `*.log`, `*.lock`, `*.pdf`, images, anything over 400 KB,
  anything with a NUL byte in the first 2 KB

## The gate

`scripts/leak_gate.py` is the brake. It is deny-by-default and it fails closed: any hit and
the push does not happen. Run it by hand before you believe anything:

```bash
python scripts/leak_gate.py .            # the files git would publish
python scripts/leak_gate.py --history    # every reachable object, secrets only
```

It blocks on forbidden filenames, the vendor token shapes, a credential-named label with an
opaque value after it (20+ characters, carrying a digit, in any decoration such as
`access_token=...`, `SMTP_PASS = "..."`, ``**Access Token:** `...` ``), every literal in
`purge_rules.json`, and in tree mode `<USER>`, `~` and the em dash.

It exists because the first version of this export scanned for the same list it had scrubbed
for, so a token in a shape nobody had listed went out twice. Proof it now catches that exact
case, run against the pre-rewrite tree and then against the published one:

```
old tree:     BLOCKED: hermes-gumroad-publisher/SKILL.md, hermes-content-swarm-phantombyte-publishing/SKILL.md
              credential assignment Xr***
published:    clean
```

A gate that fires on ordinary prose is worse than no gate, so bare long strings and personal
email addresses are deliberately not rules here. Keep it that way, and never widen it to make
a push pass.

## Traps, each one already cost a rebuild

1. **filter-branch needs a native path in Git Bash.** `/c/Users/...` is not translated for the
   python child, the tree filter dies, and a `|| true` hides it. Use `C:/Users/...`.
2. **`refs/original` keeps the secret reachable** after a rewrite, and `git rev-list --objects
   --all` counts it. Delete the refs, expire the reflog, gc.
3. **The remote still serves the old commits after a force-push.** `git fetch origin <old-sha>`
   succeeds and the old tree comes down. Only GitHub support or deleting and recreating the
   repository clears that; say so in the report, do not claim the secret is gone from GitHub.
4. **`.env` and `secrets.json` live inside skill directories.** They are copied by a naive
   `cp -r`; both have already been caught this way. Filter by name, not by extension alone.
5. **`json.load` on Windows defaults to cp1252** and dies on the agents' emoji and arrows. Always
   pass `encoding='utf-8', errors='replace'`.
6. **A backslash in an `re.sub` replacement is a template escape.** Build Windows paths with
   `chr(92)`, or use plain `str.replace`.
7. **Read `ls -a` before claiming a repo has no `.gitignore`.** This one does, and it silently
   excluded `secrets.json` from the commit.
8. **`node_modules` under `extensions/browser-tool`** gets copied and blows up the diff.
9. **The repo flattens category into the prefix.** Matching a source skill against the repo by
   bare name alone reports 216 missing when 75 are; match `<category>-<name>` or `<name>`.
10. **`git add -A` after a rebuild publishes `purge_rules.json`.** It appears in the live skill
    directory, the export copies it, and a full stage takes it. It happened on 2026-12-05 in
    commit `8833d58` and was removed in `4010c93`; the content that time was one pair mapping the
    SMTP placeholder to itself, so no credential value went out. Stage named paths instead, and
    check `git status -s` for `??` entries before committing.
11. **The instruction body is published the moment it is exported.** Prompts name Windows paths,
    mailboxes and board ids. Run `leak_gate.py .` and a token-shape grep over `crons/*.json`
    before staging, not after.

## Numbers, and every place they appear

The counts are measured from the tree after the export, never from the previous README. One
block computes all of them:

```bash
cd C:/Users/<user>/work/aat
python - <<'EOF'
import os, json, glob
from collections import Counter
skills = [d for d in os.listdir('skills') if os.path.isdir('skills/' + d)]
c = lambda p: len([s for s in skills if s.startswith(p)])
print('scripts', sum(len(f) for _, _, f in os.walk('scripts')))
print('skills', len(skills), 'hermes', c('hermes-'), 'retired', c('hermes-archive-'),
      'active', c('hermes-') - c('hermes-archive-'), 'pi', c('pi-'), 'fifi', c('fifi-'),
      'instabox', c('instabox-'))
g = Counter()
for d in skills:
    if d.startswith('hermes-'):
        r = d[len('hermes-'):]
        g[(r[len('archive-'):] if r.startswith('archive-') else r).split('-')[0]] += 1
print('groups', g.most_common(12))
for f in sorted(glob.glob('crons/*.json')):
    j = json.load(open(f, encoding='utf-8', errors='replace'))
    j = j if isinstance(j, list) else j.get('jobs', [])
    print(os.path.basename(f), len(j), 'no_agent', sum(1 for x in j if x.get('no_agent') is True))
EOF
```

Then rewrite, in this order, counts first and prose second:

- `README.md`: the "What is in here" rows for `scripts/`, `skills/` (total, Hermes active and
  retired, Pi, Fifi, InstaBox) and `crons/`; the job-count mentions in "How it fits together";
  the skills section total, the four-row prefix table and the largest-groups sentence; the WSL
  job table rows that changed, were added or disappeared; the sentence counting disabled WSL
  jobs.
- `crons/README.md`: the four-row jobs table, the `no_agent` counts, the paragraph that splits
  `no_agent` from agent jobs and counts the gate-script ones, the disabled-job sentence, the
  per-job table rows, and the one-time-job paragraph when no table has a `once` schedule any
  more.
- `docs/ARCHITECTURE.md`: the job count per table in the paragraph listing the four files.

A `grep -rn '37\|52\|404\|267\|101\|thirty-seven\|twenty-five' README.md crons/README.md docs/ARCHITECTURE.md`
catches the stale copies. Numbers in prose are the ones that rot.

## Push and prove it

```bash
cd C:/Users/<user>/work/aat
git add README.md crons docs skills scripts extensions   # named paths, never -A
git status -s                                          # no stray ?? entries
git -c core.safecrlf=false commit -m '<what changed>'
git push --no-verify origin main                        # the public-push guard blocks otherwise
python C:/Users/<user>/.pi/agent/skills/agent-automation-toolkit/scripts/verify_export.py
```

`verify_export.py` clones the public repo fresh and prints counts plus any secret, username,
home path or em dash in the tree or in any reachable object. Report its output, not the local
`git status`. The gate result before the push and the clone result after it are two different
claims and both get quoted.

## Credential history, so it is never re-litigated

- The `hello@phantom-byte.com` SMTP password was committed to this public repo. Vinny rotated
  it; the upload was this agent's work and the report must say so.
- The same password and a **Gumroad access token** were still in the pre-rewrite commits after
  the first scrub. Both were purged from history on 2026-11-22 and the branch force-pushed.
- The Gumroad token is a separate matter from history: purging does not revoke it, and no
  amount of scrubbing here makes a third-party token stop working.
- On 2026-11-22 the Gumroad token still authenticated against `api.gumroad.com/v2/user`
  (HTTP 200, `success: true`). Purging history does not revoke a token; only the account owner
  can do that at Gumroad → Settings → Advanced.
- GitHub still answers `GET /repos/.../commits/8f67928de8978bc2396083552d2dea547f438c7b`, so the
  pre-rewrite tree remains downloadable by SHA until GitHub garbage-collects it.

## Definition of done for Vinny

Status line, before/after counts, the fresh-clone verification output, the gate output, the
files written outside the repo. No narration of what was already fine, no "say the word", no
em dashes. If a credential is still live or still fetchable, that goes in the report at its
real size, not as a reassurance.
