---
name: blogger-post-from-outline
description: Use when Vinny asks for a Blogger post from an outline.
version: 1.0.0
category: content-swarm
author: Vinny Barreca
license: proprietary
metadata:
  hermes:
    tags: [blogger, content, outline, html, seo]
    related_skills: [devto-article-generator, phantom-byte-writing-style, email-sender]
---

# Blogger Post From an Outline

## When to Use

Load this when Vinny points at an `outlineN-*.txt` (or any outline file in `TODAYS DATA FILES`) and says make a post for Blogger, `phantombytesignal.blogspot.com`, or "my blog", especially when he adds "same format you use for dev.to posts."

Not this skill: the dev.to piece itself (`devto-article-generator`), the full site article (`phantombyte-content-writing`), a LinkedIn post, or X posts. The voice is identical across all of them; what changes here is the output format (HTML, not markdown), the length (the outline's own range, not dev.to's compression), and the delivery.

## Read First

- `phantom-byte-writing-style` governs every word. Second person, short paragraphs, no em dashes or any dash used as punctuation, no hedge words, concrete numbers only.
- `devto-article-generator`, for two sections only: its fact-check discipline and its cross-link close rules. Those transfer unchanged.
- The outline file itself. It already carries the verified numbers, the section skeleton, the `WHAT TO DO TODAY` checklist, and the estimated word count.

## File Shape

**HTML, body only.** No title line in the file, because the title goes in Blogger's Title field and a duplicated line is the first thing he has to delete.

```html
<p>Hook paragraph.</p>
<h2>ALL CAPS SECTION HEADER</h2>
<p>...</p>
<pre><code>... illustrative snippet ...</code></pre>
<ul><li>checklist item</li></ul>
```

- Headers are `<h2>` in ALL CAPS. The `//` outline format does not carry over; it reads as a comment artifact.
- Lists are real `<ol>` and `<ul>`, not asterisks. Markdown does not render on Blogger.
- No horizontal rules. No `<strong>` wrapped body paragraphs, except the one bold lead line of the cross-link close.
- One `<code>` inline is fine for a token the snippet prints, and it renders as code on Blogger.

## Length

Write to the outline's own stated range, not to dev.to's 800 to 1,000 word compression. An outline marked 1,400 to 1,700 lands near 1,500 and reads as a full article on his own blog. Report the actual `wc -w`.

Structure that works, at that length:

1. Hook, four short paragraphs, two numbers, then the cost to the reader.
2. THE REPEAT-RUN PROBLEM (or whatever the outline's first mechanism section is), teaching the instrument that made the failure visible.
3. The agent or applied version, carrying the per-attempt framing.
4. One illustrative snippet, in the section that needs an artifact.
5. Provenance and disclosure, compressed into one or two sections with the strongest number in each.
6. THE MEASUREMENT LAYER, the named framework as a numbered list, one line each, then the ordering rule in prose.
7. WHAT TO DO TODAY, five items, each a thing to do this week.
8. THE UNCOMFORTABLE QUESTION, one diagnostic paragraph and one short question, second person, edge on the system and never on the reader.
9. The cross-link close, the last thing in the file.

## Title

Front-load the claim, put the number early, and put the wrong assumption in the second half. 55 to 65 characters so it survives a card and a search result. It must be quotable whole if an AI answer engine lifts it, which is the GEO half of the job.

Verified shape from the measurement layer post: `AI Agents Fail a Third of Real Tasks. Your Eval Can't See It.` A colon and a subclause is the failure mode, because it turns the title into a subtitle nobody repeats.

## The Snippet

Every post ships one, including industry and methodology posts. Blogger readers are the same builders as dev.to readers.

- Label it illustrative in the sentence above the fence, and say the values are placeholders.
- Keep it around ten lines. A record shape, a validation function, a threshold check.
- It must parse AND run, and the prose must quote what it prints. A block that prints `False` earns its place only if a nearby sentence says that `False` is the number the dashboard never reports.
- Guard the zero case in any function that divides or takes a rate, and return None rather than a clean-looking zero.

## The Cross-Link Close

He wants the reader to land on `articles.phantom-byte.com`. One link, masked anchor, at the very end, below the closing question.

1. Pull the sitemap with scrapling: `~/.local/bin/scrapling extract get "https://articles.phantom-byte.com/sitemap.xml" "$SCRATCH/sitemap.txt"`, then grep the URLs themselves for candidates (`grep -o 'https://articles.phantom-byte.com/[a-z0-9-]*\.html' | grep -iE "eval|reliab|repeat|variance|provenance|audit"`).
2. Pick by argument, not keyword. The right note consumes what your post just produced. For the measurement layer post, Note #245 (BlockLock) won because the post tells the reader to run the task three times and that note says two of those runs may not be the same run.
3. **Re-read the chosen note live before quoting it.** Confirm the note number, title, date and every figure off the page. Numbers move.
4. Two beats: one bold line naming what this post gave and what the note decides, then one short paragraph with the note number, what it does with the material, and one or two of its real figures. Anchor is a phrase with the keyword inside it (`the batching layer underneath your eval harness`), never a naked URL, never "read more."

Form:

```html
<p><strong>Your harness runs the task three times. Your serving stack may not run it the same way twice.</strong></p>
<p>That is the gap <a href="https://articles.phantom-byte.com/....html">the batching layer underneath your eval harness</a> closes. Note #245 shows ...</p>
```

Blogger keeps the anchor as written and opens it in the same tab, which matches the blog's own outbound pattern.

## Fact Check

Same discipline as the dev.to skill. Every figure gets reopened at the publisher or the primary document, never taken from the data file.

- A paywalled news page still supplies its standfirst, and the primary research document behind it carries better numbers than the story ever printed. The Decoder's Humanity's First Exam piece stops at "Continue reading with THE DECODER+", and the DeepMind technical report at `storage.googleapis.com/deepmind-media/papers/hfe_tech_paper.pdf` had the full table: 544 prompts, 136 families, 85.8 percent average, the 7.6 to 80.1 point gap, 73 percent visual. Use the primary document and say so in the report.
- A Google News redirect link will not reopen. When a figure is traced to the data file only, state it flatly in the body with no added detail and list it in the report as traced-only. A wire count with no mechanism in it is still usable; an invented mechanism is not.
- Read the publisher's numbers past the headline. TechCrunch's ShellBench piece carries the per-task safety rates (79.5 percent missed pickup, 18.6 percent withheld token, 40.3 percent duplicate invoices) and the harness comparison (56 percent vs 38.1 percent on the same model) that the outline compressed away. Those are the paragraphs that make the post specific.
- Watch for the claim the data file widened. "All three went read only on October 31" was false; only Evals did, and Agent Builder had no published read-only date.

## Delivery

1. `SCRATCH=$(mktemp -d /tmp/hermes-blogger-XXXXXX)`. Never a fixed path.
2. Write `blogger-post-<slug>.html` and `blogger-post-report-YYYY-MM-DD.txt` into it.
3. Report layout: ruled sections (`====`), ALL-CAPS headings, indented blocks, blank lines between sections, and no hard wrapping. Check with `awk '{ if (length($0) > m) m = length($0) } END { print m }'`; a max line under about 200 characters means it got wrapped and is wrong.
4. Email both files through `email-sender` to `hello@phantom-byte.com`. Subject under 60 characters. Body carries the title with its character count, the labels, the suggested slug, the posting steps, and the one-line fact-check verdict. Do not paste the article into the email or the chat.
5. Verify with `scripts/verify_inbox.py --password '<literal password>' --count 4` from the email-sender skill directory, and confirm both attachment filenames on the newest message.
6. Telegram notice is a doorbell: title, labels, word count, which note you linked and that you re-read it, plus the one traced-only item.

## How to Post on Blogger (put this in the email)

- New Post, title in the **Title** field, not the body.
- Switch the editor to **HTML view**, then paste the whole body file. Pasting into Compose shows the tags as literal text.
- Labels go in the right-hand panel, not in the body.
- Set the slug by hand when the auto slug is ugly, using the claim in the title.

## Pitfalls

- The blog can return "No posts" and a 433-byte home page. That is not a fetch failure and it is not a reason to stall: it means there is no in-blog precedent for the link format, so follow the site's own outbound anchor pattern and the dev.to close rules.
- `patch` near a matched sentence can duplicate it. The measurement layer paragraph came back with "The agents built on that stack stay in production" twice after one patch. After every patch to an article file, grep the changed sentence and confirm it appears once.
- Do not let `write_file` handle a `<pre><code>` block whose lines matter without re-reading the result: it can fuse a leading comment onto the statement below, the block still parses, and the whole calculation silently becomes a comment. Run the extracted block from the delivered file and compare its printed output to the prose.
- Dash scan catches a hyphen used as punctuation, not just em dashes: `grep -nP '[\x{2013}\x{2014}]| - '`.
- Spellcheck with the venv interpreter, never bare `python3`, and expect model names, harness names and company names to flag. Verify those by hand against the source and change nothing.
- The snippet's own numbers are placeholders and the report must say so, or a reader takes an illustrative record for a vendor result.
