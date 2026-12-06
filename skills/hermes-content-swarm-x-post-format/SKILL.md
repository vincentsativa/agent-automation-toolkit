---
name: x-post-format
description: "Use for any X post. Blocks, blank lines, plain text."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [X, Twitter, Formatting, Hard-Rule]
    related_skills: [x-algorithm-post-optimization, phantom-byte-writing-style]
---

# X Post Formatting (HARD RULE)

This skill governs ONE thing: how the body of an X post is laid out on the page. It does not care how good the copy is. A post that ignores this format is a failed deliverable, full stop. Load it before writing any X post, tweet, or thread and apply it to the final output.

## When to Use

- Vinny asks for an X post, tweet, or thread, from an outline, an article, a data file, or from scratch.
- A cron job or skill is about to output copy meant for X.
- Any time a draft is about to be delivered and it reads as one block of prose.

## The format

A post is written in BLOCKS. One to three short lines per block. ONE BLANK LINE between blocks.

    Hook line, one line only.

    The numbers, in full words with spaces.

    The turn. What it actually costs you.

    Closing line or the uncomfortable question.

Four blocks is the default shape for a single post. Three is fine. Two is fine. One is never fine.

## Forbidden, every one of them

- A single unbroken paragraph. A wall of text is not an X post. This is the exact failure this skill exists to stop.
- Line breaks collapsed into spaces. Spaces and newlines are different characters and a post needs both. Do not flatten a formatted post into prose.
- Markdown bold or italics around the copy, code fences, or quotation marks wrapped around the whole post. Plain text only, so it pastes straight into X.
- Slash units and shorthand. No `400 tok/s`, no `2,200/s`, no `1.1T`. Write `more than 400 output tokens per second`, `about 2,200 in turbo mode`, `1.1 trillion parameters`. A slash is not a space, and units get written out in words.
- Bullet characters or heading markers inside the copy unless the post itself is a list.
- Preamble, sign-off, or commentary inside the copy. No "here is your post."

## Before delivering, verify

1. Count the finished string INCLUDING every newline character and state the count. It must be 280 or below. State the X-weighted count too when a link is in the post (see below).
2. Check the shape: blank line between every block, no block longer than three lines.
3. Strip any `*`, `#`, backtick, or wrapping quote from the copy.
4. Read for slash units and spell them out.

## Fitting 280 with a link in the post

Never hand-count and never trim by eye. Loop in code, not in your head: write each candidate as a Python string with the real newlines, `print(len(s))`, print the winner, and only then deliver. Newlines count, so a four-block post carries four characters of invisible weight on top of the words.

X's composer counts any URL as 23 characters regardless of how long it is, while the raw string counts every one of its characters. On a long article link that gap is large: an 85-character URL makes the post read 62 characters shorter in the composer. Measure BOTH and report both.

- Raw count: the literal string, newlines included. Use this as the gate, since it is the strict number.
- X-weighted count: raw minus the URL length plus 23. This is what the composer shows and how much room is actually left.

When the raw count is over 280 and the post must ship with the link, cut in this order, keeping the concrete proof detail and the closing question intact:

1. Filler in the hook: "Three places for an agent rule" over "Three places to put an agent rule"; drop "Only" where the line still lands.
2. Qualifiers in the middle block: "at tens of ms" over "at tens of ms per call", "enforced in Strands Box" over a longer clause.
3. Extra words in the closing question: "Which holds your refund rule?" over "Which layer holds your refund rule?".

Never cut the numbers that make the claim checkable, and never shorten or alter the URL. Then tell Vinny in one line what was trimmed to fit, so he knows what the draft lost.

## Worked example

Correct:

    Amazon made 1.1 trillion parameters free to download.

    Ergo produces more than 400 output tokens per second on Bedrock, about 2,200 in turbo mode, per AWS.

    But those speeds live on Trainium3. Open weight no longer means portable.

    Ask who owns your serving path.

Wrong, rejected on sight: the same words as one paragraph, or with bold markers around them, or with `tokens/sec` standing in for the written-out unit.

## Why this rule is absolute

Three consecutive X posts were handed to Vinny as one unbroken block of text, with shorthand units and bold markers, and he had to reject each one and explain the format himself. That is wasted work for him and it makes every post unusable in the timeline regardless of how strong the copy is. The layout is not decoration, it is part of the deliverable.
