---
name: hermes-cron-job-authoring
description: Use when a cron job spams, stays quiet, or needs editing.
version: 1.0.0
author: Fifi
license: MIT
metadata:
  hermes:
    tags: [cron, scheduler, telegram, silence, deliverability]
    related_skills: [revenue-path-rescue-ops, hermes-gateway-troubleshooting]
---

# Hermes cron job authoring and repair

How to change an existing Hermes cron job safely and prove the change landed. Applies to any job under `~/AppData/Local/hermes/profiles/<profile>/cron/`.

## When to Use

- Vinny says a scheduled job is messaging him when it should not ("only notify me when there is an email").
- A job reports "NOTHING", "OK" or similar on an empty run.
- Every run of a job carries a `Script Error` / `Script exited with code 2` banner.
- A job's prompt, schedule, delivery target, or helper script needs changing.

## Silence is a token, not a sentence

A cron run's final response is delivered verbatim. Only these suppress delivery (`cron/scheduler.py` → `_is_cron_silence_response`, shared with `gateway/response_filters.py`):

- `[SILENT]` (preferred, bracketed)
- `SILENT`, `NO_REPLY`, `NO REPLY`, whole response, first line, or last line, case-insensitive

Any other word the prompt invents (`NOTHING`, `OK`, `NO EMAIL`) is real content and gets sent to the user. When a job is meant to be quiet on a no-op, the prompt must say: *"your entire final response must be exactly `[SILENT]`, nothing else"*, and name the forbidden word so the model does not drift back to it.

Every cron prompt already carries a system frame telling the agent this. Do not rely on it: spell the sentinel into the task prompt at the no-op branch, because that is the branch the model truncates.

## The pre-run `script` field is not a data feed when the script takes arguments

The `script` field runs the file with **no arguments** every tick and injects its stdout, or a `Script Error` block, into the prompt. A helper with a subcommand CLI (`script.py list`, `--save-draft UID FILE`) exits 2 on no args and poisons every run with a script-error banner even when the agent then calls it correctly itself.

- If the prompt already runs the helper with arguments, leave `script` empty (`"script": ""` on update).
- Reserve `script` for zero-arg scripts, or `no_agent=true` jobs whose stdout *is* the message.

## Procedure: fix a job's notification behaviour

1. Read the job: `jobs.json` in the profile's `cron/` dir, prompt, `script`, `deliver`, `schedule`. Note `last_run_silent` and the latest doc in `cron/output/<job_id>/` (it shows the exact prompt, the injected system frame, and the raw response).
2. Patch it with the `cronjob_manage` tool (`action='update'`, `job_id`, full new `prompt`, `script=''` to clear), never hand-edit `jobs.json`; the running gateway owns that file and rewrites it.
3. Read back: parse `jobs.json` and print `script` and the sentinel branch of the prompt. The live file wins over the tool's echo.
4. Prove it on a real fire: `cronjob_manage(action='run', job_id=...)` executes in the background and returns a delegation handle, do not poll it. After ~45s check three things:
   - newest `usage_audit.jsonl` line for the job: `"response_silent": true`
   - `logs/agent.log`: `agent returned [SILENT], skipping delivery`
   - no new `delivered to telegram:<chat> ... message_id=` line for that run
5. Report those three lines as the evidence. A job that reported "ok" is not proof; `response_silent: false` is the fingerprint of a delivered no-op.

## Keep a failure loud while the no-op is quiet

An inbox/feed reader that returns `[SILENT]` on empty must still fail visibly: add to the prompt *"if STEP 1 errors or prints anything other than a JSON array, do not reply `[SILENT]`; put `[CRON_FAILURE]` on the first line and the exact output after it."* Otherwise a broken credential or moved mailbox is indistinguishable from an empty one and the job goes quiet forever.

## Pitfalls

- The user's ask "only notify me when there is X" is about the no-op branch, not about engine failures. Leave `failure_deliver` and failure notices alone unless named.
- `cronjob_manage update` does not clear a field you omit. Pass `''` explicitly to remove `script`, `monitor`, `workdir`, `context_from`.
- Jobs are pinned to a model at creation. Do not set `pinned` on an update; that silently re-locks the model.
- Never verify a cron change by launching the agent CLI or harness. Read `jobs.json`, the output doc, the audit log, and `agent.log`.
