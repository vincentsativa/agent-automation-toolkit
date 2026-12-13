---
name: hermes-skill-library-admin
title: Hermes Skill Library Administration
description: Use when auditing skill usage or enabling/disabling skills.
version: 1.0.0
created: 2026-12-11
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [hermes, skills, config, audit]
    related_skills: [hermes-gateway-troubleshooting]
---

# Hermes Skill Library Administration

Auditing which skills are actually used, turning unused ones off, and proving the change landed, for the active Hermes profile (`<LOCALAPPDATA>/hermes/profiles/<name>/`).

## When to Use

- Vinny asks which skills have gone unused, or tells you to shut off / turn off / prune unused ones.
- You need to enable or disable a skill, or check whether one is already disabled.
- You need to prove a `skills.*` config change took effect without booting the agent.

## Usage audit (evidence, not mtime)

Skill file mtime is when the file was written, never when it was used. Usage evidence is the `skill_view` / `skill_manage` call recorded in the profile message store.

1. Run the packaged report, it prints per-skill call counts, last-used date, the never-used list, and cron-referenced skills:

   ```bash
   python scripts/skill_usage_report.py --profile-dir "$LOCALAPPDATA/hermes/profiles/fifi" --days 90
   ```

   Source of truth: `sqlite3` on `state.db`, table `messages` (`timestamp` = unix float, `tool_calls` = JSON array). Open read-only (`file:state.db?mode=ro`), the gateway holds the DB.
2. Compare against the **loaded index**, not the skills directory: the index shows the frontmatter `name:` (falling back to the directory name when two copies share a name), and a directory can hold a skill that is already disabled.
3. Check `cron/jobs.json` before calling anything unused, a job with `"skills": [...]` or `"skill": "<name>"` loads that skill every run, with no `skill_view` message to show for it.
4. Report the measurement window and the caveat: this is tool-call evidence, so a skill read before the stored window, or injected without a call, does not appear.

## Disabling / enabling

1. Map every target to its **declared name** first, read `name:` from each `SKILL.md` frontmatter. `skills/creative/creative-ideation/SKILL.md` may declare `ideation`; `skills/mlops/cloud/modal/` may declare `modal-serverless-gpu`. Writing the directory name disables nothing.
2. Read the current list: `hermes config set` **replaces the whole list**, so always start from `hermes config get skills.disabled` and send the merged array:

   ```bash
   hermes config get skills.disabled
   hermes config set skills.disabled '["old-a","old-b","new-c"]'
   ```
3. Same-name duplicates (a backup/copy directory whose `SKILL.md` repeats the live skill's `name:`) are matched by `load_name`, the path relative to the skills root. Disable them by the qualified path:

   ```bash
   hermes config set skills.disabled '["text-to-pdf-pro","productivity/text-to-pdf-pro.backup-20260702-214856"]'
   ```

   Resolver: `agent/skill_utils.py::is_disabled_entry` matches declared `name` **or** `load_name`; the bare directory name matches neither.
4. Verify before reporting, config read-back plus the loader's own resolver, never by starting the agent:

   ```bash
   hermes config get skills.disabled                     # count + members
   cd "$LOCALAPPDATA/hermes/hermes-agent" && python -c \
     "from agent.skill_utils import get_disabled_skill_names; print(len(get_disabled_skill_names()))"
   ```

   The resolver count must equal the list length. Also assert no skill that was actually used is in the list.
5. Disabling is reversible and non-destructive: files stay on disk, the index rebuilds on the next session start. Re-enabling means removing the name from the list.

## Pitfalls

- **`patch` and `write_file` refuse `config.yaml`** with `Refusing to write to Hermes config file: … Agent cannot modify security-sensitive configuration with file tools`. Do not fall back to a shell text edit, every Hermes setting goes through `hermes config set <key> <value>` and is read back with `hermes config get <key>`.
- `hermes config set` may persist a list as a JSON-array string; skill loading normalizes it through `agent/skill_utils.parse_config_string_list`, so the quoted form on disk still filters. Do not hand-edit the file to "fix" the quoting.
- `get_disabled_skill_names()` subtracts `ESSENTIAL_SKILLS`, core skills cannot be disabled, so the effective set can be smaller than the written list.
- A count printed by `hermes config set`'s confirmation line is the *sent* value; only `hermes config get` and the resolver reflect what the process reads.
- Verify by reading config, not by running the harness: a check that boots the agent is a second agent run, not a verification.

## Support files
- `scripts/skill_usage_report.py`, usage report per skill (view counts, last-used, never-used) plus cron-referenced skills for a profile.
