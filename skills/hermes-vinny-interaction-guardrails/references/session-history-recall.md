---
name: session-history-recall
description: Use when asked to look at a past session or recall what was said before.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [Sessions, Recall, Memory]
    related_skills: [session-librarian]
---

# Session History Recall

## When to Use

- Vinny says "look at the last session", "what did we say about X", "where did we leave Y".
- You are about to claim a past conversation is unavailable.

How to actually read a past conversation.
The `session_search` tool is available in every session and reads the FTS5 message store.
Never answer that history is out of reach; run the lookup.

## Four call shapes, picked by argument

- `session_search()` with no arguments: browse the most recent sessions. Start here when he says "the last session" and you do not know which one it is.
- `session_search(query="...")`: discovery. Returns ranked sessions with a `match_message_id` for each. Use `sort="newest"` for "where did we leave X", `sort="oldest"` for "how did X start", and `limit=5` to `10` when the topic likely spans several sessions.
- `session_search(session_id="<id>")`: read a whole session. Long sessions come back truncated as first 20 plus last 10 messages.
- `session_search(session_id="<id>", around_message_id=<id>, window=10)`: scroll inside a session, window clamped 1 to 20.

## Sequence that works

1. Browse or discover to get the `session_id`.
2. Read the whole session for the shape of it.
3. Scroll the middle with `around_message_id` set to a boundary id shown in the read. The read response names exactly which ids are the boundaries.
4. Refer to the session with its `link` value written verbatim mid-sentence (`@session:default/<id>`), never in backticks and never on its own line.

## Pitfalls

- An `around_message_id` that is not present in that session errors out. Use an id the read or discovery output actually returned; ids can skip, so do not compute one by adding to a known id.
- Truncated reads are normal on long sessions, not an access failure.
- `exclude_session_ids` (cap 20) drops sessions already inspected so a later query explores instead of repeating the same hit.
- `role_filter="user,assistant,tool"` includes tool output, which is useful when the question is what a tool actually returned.
- Reading another profile's session needs `profile="<name>"` with the id split out of the `@session:<profile>/<id>` link.
- The store is content-searchable, not metadata-searchable. Age, source, and cost filters live in the `hermes sessions` CLI, not in this tool.
