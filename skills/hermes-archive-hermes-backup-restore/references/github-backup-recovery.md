# GitHub Backup Recovery, Cron Jobs & Config History

## Backup Repo

- **URL:** https://github.com/vincentsativa/windows-hermes-backup.git
- **Branch:** main
- **Schedule:** Weekly (Sunday 3 AM, via cron job `windows-weekly-backup`)
- **Script:** `~/AppData/Local/hermes/scripts/hermes-backup.py`

## What Gets Backed Up

- `config/config.yaml` and `.env`
- `skills/` (all agent-created skills, excluding .git)
- `cron/jobs.json` (full cron job definitions with prompts)
- `cron/output/` (per-job run output history)
- `memories/MEMORY.md` and `USER.md`
- `kanban/workspaces/`

## How to Recover a Cron Job Prompt

When you need the original prompt for a cron job (e.g. after accidentally modifying it):

```bash
git clone https://github.com/vincentsativa/windows-hermes-backup.git /tmp/hermes-backup
cd /tmp/hermes-backup
python3 -c "
import json
with open('cron/jobs.json') as f:
    d = json.load(f)
for j in d['jobs']:
    if j['id'] == '<JOB_ID>':
        print(j['prompt'])
"
```

Or to see all job names and IDs:

```bash
python3 -c "
import json
with open('cron/jobs.json') as f:
    d = json.load(f)
for j in d['jobs']:
    print(j['id'], j['name'])
"
```

## Critical Rules When Restoring

1. **Do NOT paraphrase or truncate.** Read the exact prompt text from the backup file. Every word, every line break, every instruction is there for a reason.
2. **Verify the full prompt** before writing it back. The backup is the source of truth, not your memory of what the prompt said.
3. **Do NOT "improve" the prompt** during restoration. The user wrote it. Restore it verbatim.
4. **Session proof (July 7, 2026):** A truncated/paraphrased restoration was rejected with "that is NOT the prompt i wrote." The full original was only found by cloning the backup repo and reading `cron/jobs.json` directly.

## Limitations

- Only one commit per week (the latest backup). No granular history between backups.
- If a cron was created and modified between two backup runs, only the latest state is preserved.
- The backup script uses `--force-with-lease` on push, so concurrent pushes from multiple machines may conflict.
