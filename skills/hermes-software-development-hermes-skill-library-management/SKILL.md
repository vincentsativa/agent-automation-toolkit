---
name: hermes-skill-library-management
description: Use when auditing or disabling Hermes skills.
---

# Hermes Skill Library Management

Auditing which skills are actually used, and switching skills off or on, in this Hermes profile. Run the scripts; do not hand-count or hand-edit YAML.

## When to Use
Vinny asks which skills are stale, unused, or junk; orders skills shut off or turned back on; or asks how many skills there are. A named list of skills plus "shut these off" is an order: execute every name in the same turn, verify, report, done. No menu, no "want me to", no partial batch.

## Where the truth lives
- Skill folders: `C:\Users\<user>\AppData\Local\hermes\skills\<category>\<name>\SKILL.md`, some at top level, plus plugin skills at `C:\Users\<user>\AppData\Local\hermes\plugins\<plugin>\skills\<name>\SKILL.md`.
- Usage record: `C:\Users\<user>\AppData\Local\hermes\skills\.usage.json`, one object per skill with `last_used_at`, `last_viewed_at`, `use_count`, `view_count`, `state`, `archived_at`.
- Off switch: the `skills.disabled` list in `C:\Users\<user>\AppData\Local\hermes\config.yaml`. Entries are skill basenames, never paths.
- Archived skills carry `state: archived` in `.usage.json`; disabled skills are named only in config. Three states, three places, and a skill can be disabled and archived at once.

## Audit procedure
1. Run `scripts/skill_usage_audit.py --days 90` with the absolute path below. It prints the denominator, the used-but-stale group with dates and counts, and the never-used group, and it skips disabled, archived, and missing skills.
2. A skill counts as used if EITHER `last_used_at` or `last_viewed_at` falls inside the window, because a skill read is a skill used.
3. Dedupe keys that repeat the same skill under a category prefix (`research/blogwatcher` and `blogwatcher` are one skill). Key by directory basename.
4. Cross-check every name against the SKILL.md directories on disk and drop the ones that no longer exist; a deleted skill is not an unused skill.
5. Plugin skills may have no usage entry at all. Say "no recorded use", never "never used", because the record can simply be absent.
6. Report the denominator: "54 of your 94 enabled skills" is a fact, "54 stale skills" is not.

## Disable or enable procedure
1. Run `scripts/disable_skills.py <name> [<name> ...]`, or the same script with `--enable` to turn skills back on. It refuses names that do not exist on disk, refuses duplicates, keeps the list sorted, detects and preserves the file's line endings, and re-parses the whole config with PyYAML before it writes anything.
2. Verify by read-back, in the same turn: the config still parses, every ordered name is present in `skills.disabled`, the count rose by exactly the number added, and `skills.auto_load` is unchanged. Quote the count in the reply.
3. The running session's skill index was built at session start, so a disabled skill can still appear in this conversation. One clause saying it drops out on the next session load is enough.

## Pitfalls
- `python3` on this machine has no PyYAML. Use `C:/Users/<user>/AppData/Local/Programs/Python/Python312/python.exe` for any YAML parse; the scripts fall back to `yaml` only when importable.
- `config.yaml` is CRLF. Splitting a raw read on `'  disabled:\n'` raises `ValueError: not enough values to unpack` because every line ends `\r\n`. Read with universal newlines, write back with `newline='\r\n'`.
- Never verify a config change by booting the agent. Reading the file back is the proof; a spawned harness is another agent run and is banned.
- Never disable by editing `.usage.json`. Config owns the off switch; the usage file owns the record.
- A name that does not exist on disk stops the run and gets reported. Guessing a near match silently disables the wrong skill.
- No deletions. Pruning to `archived` and deleting folders is the curator's job, never a side effect of a disable order.

## Scripts
- `scripts/skill_usage_audit.py`, usage audit against `.usage.json`, config, and disk.
- `scripts/disable_skills.py`, append to or remove from `skills.disabled` with validation and line-ending preservation.
