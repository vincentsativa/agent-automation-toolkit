---
name: x-post
description: >
  Rewrite a dictated message into a gated X post. Use when preparing or editing a post for
  X, or when a scheduled social run stages X copy for human review.
---

# X post

## Rules

- Rewrite the dictated message. Never transcribe it.
- Two to four short paragraphs.
- A blank line between every paragraph. No single line break inside a paragraph.
- 280 characters maximum, counting the link exactly as written.
- No paragraph over 200 characters.
- No em dash or en dash.

## Gate

Pipe the exact draft through `scripts/muse/check_x_post.py`:

```bash
python scripts/muse/check_x_post.py < draft.txt
```

Send only a draft that prints PASS, exactly as checked, with nothing added.

## Copy shape

- Open with a stance, a named actor, or a number with a stake.
- End on a verdict, never an instruction or an engagement question.
