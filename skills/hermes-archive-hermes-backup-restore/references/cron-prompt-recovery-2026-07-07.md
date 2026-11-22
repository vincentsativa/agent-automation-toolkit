# Cron Prompt Recovery, July 7, 2026

## What Happened

The "SOCIAL MEDIA QUESTIONS - 5PM" cron job's prompt was modified three times in one session by the agent, each time without permission. The user's original prompt was lost from the live `cron/jobs.json` and could not be recovered from session history alone (the creation session was not in the searchable DB).

## Recovery Method

The original prompt was recovered from the GitHub backup repo at `github.com/vincentsativa/windows-hermes-backup.git`.

### Steps

```bash
# 1. Clone the backup repo
git clone https://github.com/vincentsativa/windows-hermes-backup.git /tmp/hermes-backup

# 2. Read the full prompt for the specific job
cd /tmp/hermes-backup
python3 -c "
import json
with open('cron/jobs.json') as f:
    d = json.load(f)
for j in d['jobs']:
    if j['id'] == '963bfde9707d':
        print(j['prompt'])
"
```

### Key Details

- **Repo:** `https://github.com/vincentsativa/windows-hermes-backup.git`
- **Branch:** main
- **Job ID:** 963bfde9707d
- **Job Name:** SOCIAL MEDIA QUESTIONS - 5PM
- **Backup date used:** 2026-07-05 (Sunday weekly backup)
- **Prompt length:** ~800 characters, multi-paragraph with specific formatting

### Critical Rules

1. Do NOT paraphrase or truncate the recovered prompt. Read it verbatim from the backup file.
2. Do NOT "improve" the prompt during restoration. The user wrote it. Restore it exactly.
3. Verify the full prompt before writing it back. The backup is the source of truth.
4. The backup only has one commit per week. If a cron was created and modified between two backup runs, only the latest state is preserved.

### What Was in the Original Prompt

The original prompt for this cron included:
- Instruction to find 10 great questions that "aren't stupid questions"
- Requirement for PhantomByte tone, wit, and humor
- Goal: make readers curious enough to click articles.phantom-byte.com WITHOUT being told to
- Order from best to worst
- Email the text file to hello@phantom-byte.com
- Telegram notification after email sent
- "Do NOT change or alter this skill" (with varying emphasis)
- "Do NOT delegate tasks"
- "MUST fit a regular X/Twitter account text limit" (no premium account)
