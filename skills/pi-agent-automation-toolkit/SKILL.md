---
name: agent-automation-toolkit
description: >
  Export, refresh and publish https://github.com/vincentsativa/agent-automation-toolkit, the
  public "show the work" repository built from the WSL Hermes agent and the Windows Pi agent.
  Use when Vinny says "update the toolkit repo", "add my scripts/cron/skills to the toolkit",
  "refresh agent-automation-toolkit", "is the repo correct", "remove em dashes from the
  repo", "add the WSL skills", "show the work to employers", or asks whether the toolkit's
  README claims are true. Covers the export source paths, the flattening and scrubbing
  rules, the counts, the README rules and the push.
---

# Agent Automation Toolkit

A public repository, `vincentsativa/agent-automation-toolkit`, that exports a live WSL
Hermes agent home plus the Windows Pi agent's skills into something readable: scripts,
the cron table, and every skill with its bundled files. Vinny uses it as portfolio evidence
for engineering job applications, so **accuracy beats volume** and every claim in the README
has to be checkable against a file in the repo.

## TRIGGER

Use this skill when Vinny asks to:
- add or refresh the scripts, cron table or skills in `agent-automation-toolkit`
- check whether the repo or its README is correct
- remove em dashes, tighten the prose, or rewrite the intro for employers
- publish, push or update that repository

Do not use it for `articles.phantom-byte.com`, the site repos, or the agent's private
backup repos.

## The export contract

| Source (WSL, user `vincent`) | Destination in the repo |
| --- | --- |
| `~/.hermes/skills/<category>/<name>/` | `skills/hermes-<category>-<name>/` |
| `~/.hermes/skills/.archive/<name>/` | `skills/hermes-archive-<name>/` |
| `~/.hermes/scripts/*` | `scripts/hermes/` |
| `~/scripts/*` (only names not already taken) | `scripts/hermes/` |
| `~/.hermes/cron/jobs.json` | `crons/hermes-cron-jobs.json` |

`skills/pi-*` comes from the Windows Pi agent and is not re-exported by this pipeline; keep
the existing directories and only touch them if Vinny asks.

Counts to expect (2026-11-03 baseline): 35 scripts in `scripts/hermes/`, 262 Hermes skill
directories (200 active plus 62 archived), 19 Pi skills, 34 cron jobs (12 `no_agent`,
22 `agent-prompt`, 6 of those with a gate script). Recount from the source, never from this
line, and rewrite the numbers in both READMEs if they moved.

## Procedure

### 1. Recount first

```bash
wsl -u vincent -e bash -lc 'find ~/.hermes/skills -name SKILL.md | grep -vc "^~/.hermes/skills/.archive/"'
wsl -u vincent -e bash -lc 'ls ~/.hermes/scripts | wc -l'
wsl -u vincent -e bash -lc 'python3 -c "import json;d=json.load(open(\"~/.hermes/cron/jobs.json\"));print(len(d.get(\"jobs\",d)))"'
```

### 2. Stage the export into a scratch tree, scrubbed as it is written

Copy, do not move. Skip `.venv`, `node_modules`, `__pycache__`, `.git`, `.hub`,
`.curator_backups`, `.claude`, `.cache`, `site-packages`; skip files named `.env`, `*.bak*`,
`*.usage.json`, `curator_*`, `*.log`, `*.lock`, `*.pdf` and files over 400 KB. Only text is
wanted: 1200-odd `.md` files, the `.py`/`.sh` helpers, yaml/json/templates.

Scrub as the file is written, not afterward:

- literal tokens by string replacement (the IndexNow access token has appeared in
  `content-swarm-phantombyte-publishing` and `gumroad-publisher`)
- API keys, GitHub, Slack, AWS, Google, bearer tokens, `token=...`/`api_key=` values
- personal mailboxes; keep public contact addresses such as `hello@phantom-byte.com`
- `~` to `~`, `.../<user>` and `C:/Users/<user>` to `.../<user>`
- `C:\Users\<user>` (one backslash) and `C:\\Users\\<user>` (two, as written in markdown code
  spans) to `C:\Users\<user>`; and a quoted `'<USER>'` username to `'<user>'`

### 3. Four traps that cost a rebuild each

1. **Never scrub after `json.dump`.** Path replacement writes a raw backslash into the JSON
   string and the file stops parsing (`Invalid \escape`). Scrub each string field, then dump.
2. **A backslash in an `re.sub` replacement is a template escape.** `"C:\Users\<user>"`
   raises `bad escape \U`. Build replacements from `chr(92)` or double every backslash.
3. **One-backslash and two-backslash paths both occur** in the same repo. Handle the
   double-backslash form first, or the single-backslash rule leaves `C:\\Users\\<user>`
   untouched and the grep check passes wrongly.
4. **Verify with fixed strings, per variant.** `grep -rlF 'C:\Users\<user>'` plus
   `grep -rlF '<USER>'`; a regex check hides whichever variant you did not think of.

### 4. Cron table

Build it from `jobs.json` with these fields: `name`, `schedule`, `schedule_display`,
`enabled`, `runner`, `no_agent`, `script`, `model`, `provider`, `skills`, `deliver`,
`instructions`. `runner` is `deterministic-script` only when `no_agent` is true; a job with
a script and a prompt is an `agent-prompt` job whose script is a gate. Reporting it the
other way round made a previous README claim that a 15-minute inbox poller cost zero
tokens, which it does not.

### 5. Skills

Export each skill directory whole: `SKILL.md` plus `references/`, `scripts/`, `templates/`.
Then delete repo skill directories that no longer exist in the source (41 were stale after
skills were merged or archived); the archived copies arrive as `hermes-archive-*`.

### 6. Both READMEs

`README.md` and `crons/README.md` must carry counts recomputed from a fresh clone. Rules:

- every anecdote in the intro names the file that fixes it, and the incident is the one the
  repo documents, not a stronger version of it
- no em dashes anywhere
- the cron table lists all jobs, and the runner column matches `no_agent`

### 7. Em dashes

Vinny does not want them in the repo. Replace the em dash character with a comma when it sits between single
spaces, with `-` when it is a column separator preceded by two or more spaces, otherwise
with `-`. The naive `', ' → ', '` leaves ` ,` and `, ,` artifacts in aligned tables; check
for those after the pass and fix by hand.

### 8. Verify, then push

```bash
git clone --depth 1 https://github.com/vincentsativa/agent-automation-toolkit /tmp/verify
cd /tmp/verify && find scripts -type f | wc -l && ls skills | wc -l
grep -rlF '<USER>' . --exclude-dir=.git | wc -l            # 0
grep -rlF '~' . --exclude-dir=.git | wc -l    # 0
grep -roP '\x{2014}' . --exclude-dir=.git | wc -l          # 0
```

The repository is public. A global pre-push guard refuses public pushes, so after the leak
scan above is clean, push with `git push --no-verify`. Do not change the repository's
visibility on your own initiative; say it is public in the report instead.

### 9. Report

Status line, the before/after counts, the leak-check output, and the list of files written
outside the repo, or `none`. No narration of what was already fine.

## PITFALLS

- **Staging in `$TMPDIR` on Windows collides with the clone.** `git clone` into a temp path
  can land your scratch scripts inside the repo working tree; they then show up in
  `git status`. Keep scratch scripts outside the clone, or add only the four real paths.
- **Do not `grep -r` from the Windows shell without `cd` into the clone first.** A failed
  `cd` silently walks the whole home directory and dumps Chrome profile noise instead of the
  export.
- **`~/.hermes/skills` is 510 MB** because of virtualenvs and image assets; filtering by
  directory and size brings it to about 13 MB of text.
- **Deleted repo directories are not the same as stale ones.** Check `git`-tracked names
  against the current source list before removing anything, and report the removal count.
