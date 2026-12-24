---
name: vinny-positions-update
description: Use when Vinny adds a view. Update both position files.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes.tags: [Vinny, Positions, Preferences, Articles, Outlines, Social-Posts]
  hermes.related_skills: [phantom-byte-writing-style, x-algorithm-post-optimization, ghostwriter-terminal]
---

# Updating Vinny's Positions

## When to Use

- Vinny says to add, change, or remove one of his views, stances, opinions, or preferences for social posts, articles, or outlines.
- Any request to update "my preferences" or "my views" for content.

## Steps

When Vinny tells you to add, change, or remove one of his views, edit these two files, and only these two:

1. `~/.hermes/skills/content-swarm/x-algorithm-post-optimization/SKILL.md`, section `### Vinny's positions (use these, never invent others)` (around line 311).
2. `~/.hermes/skills/content-swarm/phantom-byte-writing-style/references/vinny-positions.md`, the long-form mirror used for articles, outlines, tutorials, and revisions.

Both files must be updated in the same turn so they never diverge. Both files state this rule themselves.

## Format

Add one bullet in the same style as the existing entries: bold title sentence, then his argument in his own words, then any explicit guardrail he gave.

Example:

`- **NVIDIA buying Hugging Face is a good thing.** He sees the deal as NVIDIA getting access to all that training data, which gets us better chips and better open source models that can compete with frontier. Do not write the deal as a threat to open weights, and never argue that repositories need to be exported off Hugging Face or that open infrastructure on loan is not open.`

Keep the wording as close to what he said as possible. Never soften, exaggerate, or add arguments he did not make. For a change or removal, edit the exact bullet in both files.

Keep each bullet direct and short: the stance in his words plus the guardrail, nothing else. No narration of the news story, no restated facts, no filler clauses. Bloat is a defect he corrects.

## Hard rules

- Never write his views to memory. Memory is not the file for his positions and must not be touched when he asks to add a view.
- Never condense or edit other memory entries to make room for anything he says.
- Never put a position in only one file or invent a position he did not state.
- After editing, report the two file paths and the bullet text, and confirm the memory was not touched.
