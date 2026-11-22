---
name: instabox-backup
description: Use when told to back up this machine.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [backup, github, skills, sandbox]
    related_skills: [vinny-github-repos, github]
---

# instabox backup

## When to Use

Load this when Vinny says back up this machine, back up the sandbox, snapshot the skills, or asks which repo this box's backups go into.

This machine backs up to **https://github.com/vincentsativa/instabox-Hermes-agent** (private, branch `main`).

That is the answer to "which repo do backups go into". The Windows machine backs up separately to `vincentsativa/windows-hermes-backup`; never mix the two.

## Procedure

0. Check write access before building. A build plus commit is wasted work if the token cannot write to the target repo, and the check is one request:

   ```bash
   export TOK=$(grep -m1 '^GITHUB_TOKEN=' /data/home/.hermes/.env | cut -d= -f2-)
   curl -s -o /dev/null -w '%{http_code}\n' -H "Authorization: Bearer $TOK" \
     https://api.github.com/repos/vincentsativa/instabox-Hermes-agent
   ```

   `200` means the repo is visible to the token; `404` means the token's fine-grained repo selection does not include it, and the push will fail with 403 no matter what else is correct. Resolve the credential first (see Write access).

1. Build a fresh staging copy:

   ```bash
   python3 ~/.hermes/skills/productivity/instabox-backup/scripts/build_backup.py
   ```

   Output goes to `/data/home/.hermes/cache/scratch/instabox-Hermes-agent`. The script copies `skills/`, `memories/MEMORY.md`, `memories/USER.md`, `SOUL.md`, `MACHINE.md`, `AGENTS.md`, `config/config.yaml` (redacted) and `cron/*.json`, then writes `manifest.json`.

2. Verify zero live secrets before committing. Do not trust pattern matching on token prefixes; the authoritative check derives the actual live values and greps the staged tree for each one, which is what step 7 of the script does. Inspect its report, and confirm independently:

   ```bash
   cd /data/home/.hermes/cache/scratch/instabox-Hermes-agent && git grep -n -E "nvapi-|am_us_|ghp_[A-Za-z0-9]{30}|github_pat_" | head
   ```

   A hit that is a placeholder inside a `references/` doc is fine. A hit matching a real value from `config.yaml` or `.env` is not: scrub it and say so. Prefix greps miss keys written as `api_key: nvapi-...` where the key name contains no hint, so always finish with the value scan, not this grep alone.

3. Commit and push:

   ```bash
   cd /data/home/.hermes/cache/scratch/instabox-Hermes-agent
   git add -A && git commit -m "Backup $(date -u +%Y-%m-%d)"
   export TOK=$(grep -m1 '^GITHUB_TOKEN=' /data/home/.hermes/.env | cut -d= -f2-)
   GIT_TERMINAL_PROMPT=0 git -c credential.helper='!f() { echo username=vincentsativa; echo "password=$TOK"; }; f' \
     push -u https://github.com/vincentsativa/instabox-Hermes-agent.git main
   ```

   Never paste the token into a remote URL, `.git/config`, a commit, or chat. The credential helper above keeps it in the environment only.

4. Verify the push landed, do not trust the exit code:

   ```bash
   curl -s -H "Authorization: Bearer $TOK" \
     https://api.github.com/repos/vincentsativa/instabox-Hermes-agent/commits/main \
     | python3 -c "import sys,json;d=json.load(sys.stdin);print(d['sha'][:8], d['commit']['committer']['date'])"
   ```

## What stays out

`hermes-agent/` (2.7 GB upstream source, reinstallable), `cache/`, `logs/`, `sessions/`, sqlite databases, `auth.json`, `mcp-tokens/`, gateway sockets, `.env`. Config values are replaced with `[REDACTED-BACKUP]`; the live ones stay on the machine only.

## Write access and credential scope

Verified working 2026-10-30: the `GITHUB_TOKEN` in `/data/home/.hermes/.env` has Contents: Read and write on `vincentsativa/instabox-Hermes-agent`, `gh` is authenticated as `vincentsativa` in `/data/home/.config/gh/hosts.yml`, `~/.git-credentials` holds the same token (mode 600), and the staging repo has `origin` set to the GitHub URL. Pushing works with no extra flags.

One-command path, which is the whole procedure now:

```bash
bash ~/.hermes/skills/productivity/instabox-backup/scripts/push_backup.sh
```

It rebuilds, commits when the tree changed, pushes to `main`, and prints the remote head it reads back from the API. Run it, then report the sha it prints. If it prints `no changes since last backup`, the repo is already current and that is a success, not a failure.

The trap that used to block this, so it is recognized if it returns: a fine-grained PAT with `Selected repositories` can create a repo and still get 404 on it afterwards, because a newly created repo is not added to the token's selection. Symptoms are `GET /repos/{owner}/{repo}` returning 404 with `GET /user` returning 200, and git saying `Write access to repository not granted`. The fix is adding the repo to the token's Repository access with Contents: Read and write, which is now done. Never paste the token into a remote URL, `.git/ config`, a commit, or chat.

## Creating the repo

Ask GitHub for the name and take the slug it returns; repo names cannot contain spaces, so a requested display name like "instabox Hermes agent" lands as `instabox-Hermes-agent`.

```bash
curl -s -X POST -H "Authorization: Bearer $TOK" \
  -d '{"name":"instabox Hermes agent","description":"Hermes Agent backup from the instabox sandbox","private":true,"auto_init":false}' \
  https://api.github.com/user/repos | python3 -c "import sys,json;print(json.load(sys.stdin)['full_name'])"
```

Report the resolved slug in the reply so the push URL is never guessed.

## Restore

```bash
cp -r skills/* ~/.hermes/skills/
cp memories/MEMORY.md memories/USER.md ~/.hermes/memories/
cp config/config.yaml ~/.hermes/config.yaml   # refill [REDACTED-BACKUP] values
cp SOUL.md ~/.hermes/SOUL.md
```

## Notes

- Backups are always produced by the script, never by hand-editing the repo.
- The script clears the staging directory but keeps `.git`, so re-running it does not destroy the local commit history. If `.git` is ever missing, the script was run by an older copy: `git init`, commit, and continue.
- Skill bodies can themselves quote credentials (the `email-sender` skill used to contain a live SMTP password). The script scrubs the staged copy and records every scrubbed file in `manifest.json`. Never push a tree that was not scrubbed.
- `cron/jobs.json` exists on the Windows machine but not on this sandbox unless jobs have been scheduled here.
