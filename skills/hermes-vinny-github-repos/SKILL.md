---
name: vinny-github-repos
description: Use when told to check Vinny's GitHub for repos, skills, or work done by his other agents. Account is vincentsativa, token in ~/.hermes/.env; windows-hermes-backup holds the skills tree and every scheduled-agent output.
---

# Where Vinny's repos live

## Account

- GitHub login: **`vincentsativa`** (display name Vinny Barreca)
- Public handles like `phantombyte`, `phantom-byte`, `vinnybarreca` do **not** exist. Do not search them, the login is `vincentsativa`.
- Anonymous search and `github.com` link scraping on `phantom-byte.com`, `articles.phantom-byte.com` and `dev.to/phantom-byte` find nothing. The repos are reachable with the token, so go authenticated first.

## Auth

`GITHUB_TOKEN` sits in `/data/home/.hermes/.env`. Never print it, never paste it into chat or a file. Use it inline:

```bash
TOK=$(grep -m1 '^GITHUB_TOKEN=' /data/home/.hermes/.env | cut -d= -f2-)
curl -s -H "Authorization: Bearer $TOK" https://api.github.com/user | python3 -c "import sys,json;print(json.load(sys.stdin)['login'])"
```

`gh` is not consistently authenticated on this box. Prefer curl + the token.

## The repos

Run the listing command below first and trust its output over the table; the table is orientation, the API is truth. Repos get added, renamed and made private between sessions, so never answer from the table alone when the token is available.

```bash
TOK=$(grep -m1 '^GITHUB_TOKEN=' /data/home/.hermes/.env | cut -d= -f2-)
curl -s -H "Authorization: Bearer $TOK" \
  "https://api.github.com/user/repos?per_page=100&affiliation=owner,collaborator,organization_member&sort=updated" \
  | python3 -c "import sys,json;[print(('PRIV' if r['private'] else 'pub '), r['full_name'], '|', r.get('description')) for r in json.load(sys.stdin)]"
```

| repo | visibility | what it is |
|---|---|---|
| `vincentsativa/windows-hermes-backup` | private | Full Hermes Agent backup from his Windows machine: `skills/`, `config/`, `cron/`, `memories/`. Canonical source for his custom skills. |
| `vincentsativa/instabox-Hermes-agent` | private | Backup of THIS sandbox. Destination for "back up this machine" requests; procedure and credential caveats live in the `instabox-backup` skill. Never confuse it with the Windows repo. |
| `vincentsativa/phantom-byte-funnels` | public | Landing pages and sales funnels for PhantomByte. |
| `vincentsativa/phantom-byte-landing-page` | public | Landing page deployed on phantom-byte.com. |

## Reading files without cloning

```bash
TOK=$(grep -m1 '^GITHUB_TOKEN=' /data/home/.hermes/.env | cut -d= -f2-)
curl -s -H "Authorization: Bearer $TOK" -H "Accept: application/vnd.github.raw" \
  "https://api.github.com/repos/vincentsativa/windows-hermes-backup/contents/skills/rotunda-browser/SKILL.md"
```

Tree listing (one call, whole repo):

```bash
curl -s -H "Authorization: Bearer $TOK" \
  "https://api.github.com/repos/vincentsativa/windows-hermes-backup/git/trees/main?recursive=1"
```

## "Find something from my other agents"

When Vinny says go to GitHub for something one of his other agents made, did, or ran, the answer is almost always in `windows-hermes-backup`. Do not rely on GitHub code search: `GET /search/code?q=term+repo:vincentsativa/windows-hermes-backup` returned `total_count: 0` for `rotunda`, `funnel`, and `ghostwriter` on 2026-10-30, all of which demonstrably exist in that repo. Download the zipball and grep locally instead. 82 MB, about 7 seconds.

```bash
TOK=$(grep -m1 '^GITHUB_TOKEN=' /data/home/.hermes/.env | cut -d= -f2-)
mkdir -p /data/home/.hermes/cache/scratch/backup && cd /data/home/.hermes/cache/scratch
curl -sL -H "Authorization: Bearer $TOK" -o backup.zip \
  "https://api.github.com/repos/vincentsativa/windows-hermes-backup/zipball/main"
rm -rf backup && mkdir backup && cd backup && unzip -q ../backup.zip && cd *
grep -ril "the term" . --include=*.md | head -20
```

Repo map, 4,084 files, `truncated: false`:

| path | files | what is in it |
|---|---|---|
| `skills/` | 1,550 | the whole Hermes skills tree from his Windows box, including categories that do not exist on this machine (`prospecting`, `mlops`, `red-teaming`, `data-science`, `pinterest`, `smart-home`, `telegram-workflow`, `user-profile`, `yuanbao`, `behavioral`) |
| `skills/.archive/` | 384 | retired skills, still searchable |
| `skills/.curator_backups/` | 44 | pre-merge copies from skill consolidation |
| `cron/output/<job id>/` | 1,916 | dated `.md` outputs of every scheduled agent run, one folder per job |
| `cron/jobs.json` | 1 | the 7 job definitions: `windows-weekly-backup` (the job that pushes this backup, daily 03:00), `EMAIL TASK PROCESSOR (Karma/15min)`, and five disabled ones (Pinterest posts, brush teeth reminder, social media questions, two Ollama version checks) |
| `config/` | 2 | `config.yaml` and `.env` |
| `memories/` | 2 | `MEMORY.md` and `USER.md` from that machine |

So "what did my agent do about X" is usually `cron/output/*/` plus a `grep`, and "the skill my agent wrote for X" is `skills/`.

## The skills backup specifically

`windows-hermes-backup/skills/` mirrors a full Hermes skills tree. When Vinny says "the version from my Windows machine", he means a skill under that tree.

Copies pulled from it already live here: `rotunda-browser` and `scrapling` (their Windows leftovers are kept as `references/from-windows-machine.md` inside each skill), and `content-swarm/x-algorithm-post-optimization`.

### Pulling one skill into this machine

He names skills by description, not by folder, so the name he uses is not the directory name. Identify, confirm, then copy.

1. **Enumerate candidates, do not guess a folder.** Parse every `SKILL.md` in the extracted backup and filter on name plus description:

```bash
cd /data/home/.hermes/cache/scratch/backup/*/ && python3 - <<'PY'
import os,re
for root,_,f in os.walk('skills'):
    if 'SKILL.md' not in f: continue
    t=open(os.path.join(root,'SKILL.md'),encoding='utf-8',errors='replace').read()
    nm=re.search(r'^name:\s*(.+)$',t,re.M); ds=re.search(r'^description:\s*(.+)$',t,re.M)
    n=(nm.group(1).strip().strip('"') if nm else root); d=(ds.group(1).strip() if ds else '')
    if re.search(r'PATTERN', n+' '+d, re.I): print(root,'|',n,'|',d[:80])
PY
```

2. **Confirm by content, not by name.** Grep the backup for something distinctive he described, and copy only the file that contains it:

```bash
grep -rl -E "param\.rs|BidirectionalFollowReplyWeightBoost|OonWeightFactor" . --include=SKILL.md
```

A topic word like `twitter` matches a dozen unrelated skills; a constant, table header, or tool name matches exactly one.

3. **Copy the skill directory, and only it.** A sibling skill in the same category is not implied by the request. Copy the one that matched, add the rest only if he asks.

4. **Check for a newer bundled copy first.** Hermes ships its own tree at `~/.hermes/hermes-agent/skills/<category>/<name>/SKILL.md`. `diff` it against his version: if the bundled one is newer, install that as the live `SKILL.md` and keep his under `references/from-windows-backup-<version>.md`, keeping his extra reference files.

5. **Verify before reporting:** `skill_view(name)` returns `readiness_status: available` and `skills_list(category=...)` lists it.

### Pitfalls that cost a round trip

- **A skill can exist and still be invisible.** `skills.disabled` in `~/.hermes/config.yaml` hides the directory from `skills_list` and from his agent entirely, which makes a skill look absent. Check that list before concluding anything is missing. `patch` refuses to write `config.yaml` and `hermes config set` warns the key is unrecognized while writing it correctly, so set the whole list in one call and re-grep the file to confirm.
- **Do not enable, install, or copy anything he did not ask for.** Enabling a disabled skill, installing its CLI, or pulling a companion skill all read as "you did the wrong thing" even when each is individually defensible. When a detour turns out unrequested, revert it to the exact prior state (re-add the name to `skills.disabled`, delete the copy) and say so in one line.
- **Copied skill bodies stay verbatim, em dashes and all.** The no-em-dash rule governs prose you write, not his upstream skill text. Do not restyle a skill you pulled.
- **Report `name` and `description` from the installed file**, not the folder path. He identifies skills by their description line.

## Rules

- Authenticate before searching for a repo. Handle and name searches against guessed logins return nothing for this account, and scraping `phantom-byte.com` for a `github.com` link finds none, so a failed public search proves nothing about whether the repo exists. Enumerate `/user/repos` with the token instead.
- Private repo means the authenticated endpoint, always. An unauthenticated request returns 404, not 403, so a 404 does not mean the repo is missing.
- A 404 for a repo you can see in the browser can mean the token's fine-grained repository selection excludes it, not that the repo is absent. Distinguish by whether the token also has account-level powers: if it can create the repo but then 404s on its contents endpoint, the scope is the problem, and writes will fail with 403 `Write access to repository not granted`. The fix and the probe are in `instabox-backup` under Write access and credential scope.
- Do not `git clone` the backup repo into the workspace just to read one file. Use the contents endpoint, or the zipball + grep recipe above for searching.
- Never write the token to disk (`/tmp/ghtok` and similar were a workaround, not a convention). Read it from `.env` at call time.
- `config/.env` exists in that repo and holds real secrets from the Windows machine. Never fetch, print, or quote it. If a search lands on it, say it is a secrets file and stop.
