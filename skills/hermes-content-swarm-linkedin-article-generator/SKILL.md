---
name: linkedin-article-generator
description: Use for LinkedIn long-form articles from an outline.
category: content-swarm
---

# LinkedIn Article Generator

## When to Use

Load this when Vinny says "turn this into a LinkedIn article", "write a LinkedIn article", or names an `outlineN-*.txt` (usually a Windows path under TODAYS DATA FILES or Downloads, translated to `/mnt/c/...`) and the destination is a LinkedIn long-form article rather than a feed post. The AEO/SEO/GEO ask is the default companion and this skill assumes it.

Not this skill: a LinkedIn feed post (`linkedin-post-generator`: short, hashtags, 3,000 character cap), a dev.to or Blogger piece (`devto-article-generator`), or the site article (`phantombyte-content-writing`). The voice (`phantom-byte-writing-style`) and the fact-check discipline are shared; the format, length and delivery differ.

## Deliverable

Two `.txt` attachments emailed to `hello@phantom-byte.com` through the `email-sender` skill, subject under roughly 60 characters, verified with the IMAP read-back:

1. `linkedin-article-<slug>.txt`, the article body alone, ready to paste into the LinkedIn article editor.
2. `linkedin-article-report-YYYY-MM-DD.txt`, the publishing pack, the fact check, the measurements and what changed from the outline.

Build both in a `mktemp -d /tmp/hermes-liarticle-XXXXXX` scratch dir and hold the dir for the session so a later revision round can edit the shipped file.

## Article Format

- **Plain text, not markdown.** LinkedIn's article editor does not parse markdown; pasted `##` and `**` show as literal symbols. Ship ALL CAPS section headings on their own line, a blank line around each, no markdown, no horizontal rules, no bold markers.
- Keep the outline's section names and order. The outline is the spec; the article is the outline written out, not a new structure. A revision brief can replace the ALL CAPS headers with question-form Title Case headings; see Revisions.
- Keep the title OUT of the body. The editorial headline is a separate field. The title lives in the email body and the report, so it never pastes twice. A revision brief that orders a headline as line 1 overrides this; see Revisions.
- Paragraphs of 1 to 4 sentences, each authored as one unwrapped line. Second person. No em dashes, en dashes, or hyphens used as dashes. No hashtags in the body by default (feed-post device); a revision brief that orders them ships 3 to 5 on the last line, see Revisions.
- Length: the outline's stated length governs (typically 2,200 to 2,800 words), and LinkedIn's limit for an article body is 125,000 characters per LinkedIn Help, so the article always fits the publisher. No character cap to design around.
- LinkedIn's feed post cap is 3,000 characters per LinkedIn Help. When Vinny says the piece "doesn't fit on LinkedIn," he means that cap: ship a compressed post version (headline line first, acronyms defined, hashtags last) measured with `wc -m` under 3,000, and say in the email which cap applies to which field. Never answer that complaint with the 125,000 article limit alone.
- Cross-references to prior PhantomByte notes stay in prose (note number, title, what it said), no URL in the body.
- An operator position the outline asks for goes in as one first-person sentence in his voice; keep the surrounding facts neutral and argued by nobody.
- The outline can repeat itself (a stock-price line in the hook and again in a body section). Check for a duplicated block and cut one.

## AEO / SEO / GEO Pack (report file)

When the ask names AEO, SEO or GEO, include these items in the report. They are structural, not keyword stuffing:

- **Three title options**, 53 to 68 characters, on three axes: a number-led card title (shipped default), a thesis title, a category title. State each length.
- **Meta description**, under 200 characters, a direct answer to the thesis. LinkedIn has no meta field for articles; the first two paragraphs are what the feed card and snippet show, so state that this line is for republish, newsletter or syndication.
- **Target queries**, five to seven phrasings the piece answers, and an **entities** list of the names the body makes findable.
- **Direct-answer opener under every heading**: one or two sentences, 23 to 55 words, standing alone without the paragraph under it. No "Short answer:" label. Measure every block and put the word counts in MEASUREMENTS.
- **Definitions at first use** of any acronym or coined term a reader would search: DSO, RPO, vendor financing, the named frameworks.
- **Frameworks and checklists as numbered lists**, one unwrapped line per item, so the answer-engine extractor and a paste without formatting both survive.
- **Publishing steps** in the report: create the article, paste the body, set the headline from the options, select each heading line (ALL CAPS by default, Title Case question headings after a revision) and apply the editor's heading style, insert the links, and confirm the first two paragraphs are the preview.
- No hashtags in an article by default; when a revision brief orders them, put 3 to 5 on the last line after the final comment question.

## Links

Plain text carries no hyperlinks, so the article body names sources in prose ("the Financial Times reported", "per Reuters", "the Federal Register shows") and the report carries a **SOURCE LINKS TO INSERT** list: anchor text from the body, then the URL, one per source, with the status check result per link. He selects the anchor in the editor and inserts the link.

Status-check every URL with `curl -s -o /dev/null -w '%{http_code}' -A 'Mozilla/5.0'` and no `-L`. A 403 is a bot wall on a live page, not a dead link: keep the source and say so. A 301/302/308 means re-check with `-L` and write the canonical form (trailing slash on news and .gov paths) into the report. A government page that 302s curl to a bot-check while scrapling fetched its full text is live.

## Fact Check

Re-verify every figure against the publisher before writing; the day's data file is a lead only. Report sections: PRIMARY SOURCES, VERIFIED, CORRECTED FROM THE OUTLINE, NOT CLAIMED, MEASUREMENTS, WHAT CHANGED FROM THE OUTLINE.

- **Read the operative text of a rule, not the outline's paraphrase.** A regulatory item in an outline drifts in three predictable ways: the publication or effective date differs from the announcement date (cite the date in the register), a summary calling it "a license required for data centers in X to buy" can actually be a destination-based export license with an exemption for US-headquartered buyers subject to reporting, and an "including" list of countries or items is incomplete. State the exemption clause in the body.
- **When outlets disagree on the members of a list** (which chip is the fourth in a suspension), state both versions and name the sources rather than picking one; then keep only the names every source agrees on in the headline sentence.
- **When two outlets print slightly different closing prices, use range wording** ("closed below $124") instead of choosing a number nobody can reconcile.
- **Recompute anything derived:** receivables growth, DSO, percentage changes. GrowthEngineer-style calculator posts carry the arithmetic done from filings; cite the filing figures and the computed result, and attribute the computation.
- A tracker's "no recent warnings on three of four steps" is the diagnostic, not a headline: say which step carries the warning.
- Record every figure that was verified then cut in NOT CLAIMED with the reason.
- Run the dash grep, the per-block sentence count (no prose block over four sentences), the `awk` max line length, the continuation check, and pyspellchecker over a word list in a per-run venv on BOTH files before sending. Fill MEASUREMENTS last, from the files as they stand.

## Revisions

He revises by downloading the emailed pair and sending a numbered edit list. Every item is an order; apply all of them in one pass, do not defend the first draft, and report what changed item by item.

- **Both filenames carry `-revised`** (`linkedin-article-<slug>-revised.txt`, `linkedin-article-report-revised-YYYY-MM-DD.txt`) and the subject says "revised". An unlabelled pair reads as the first draft sent twice. Verify the read-back on "revised".
- **Compute before and after from the two files, never from memory.** Keep the first-pass file in the same scratch dir, then diff counts in Python: words, characters, blocks, ALL CAPS headings, hashtags, note names in the body, hook word count, opening sentence length. Put them in the revision report's WHAT CHANGED section.
- **A revision brief outranks the first-pass defaults, so apply it literally and do not cite the default back.** The recurring reversal set on AEO revisions: the supplied headline becomes line 1 of the body (the report notes: keep line 1 or set the LinkedIn headline field, never both); ALL CAPS headers become natural-language question headings in Title Case, reusing the brief's own heading examples verbatim; the two remaining headings drop to Title Case; a comment question is appended after the closing question; and 3 to 5 hashtags go on the last line. Keep the heading count and section order; only the casing and phrasing change.
- **When the brief cuts backlinks to "save them for the first comment",** remove the note names from the body, keep the analytic point the sentence was making, and add a FIRST COMMENT LINKS block to the report listing the note URLs with their status check.
- **When the brief asks to split dense blocks or tighten a list,** split at the joint where the idea changes and report the per-item character lengths. Rewrite the list item rather than trimming words out of the same sentence shape.
- **Acronym casing stays one form across the body.** Spell the term out at first use, put the brief's chosen form in parentheses (CapEx, DSO, RPO, BIS), and use that exact capitalization everywhere after, including in the title and in list items.
- **The fact check carries forward when no figure changed.** State that plainly in the report's FACT CHECK section, keep the VERIFIED and CORRECTED lists, and re-verify only figures the revision actually touched.
- **Re-run every check on the revised files after the last edit:** dash grep, block sentence count, max line length, continuation check, pyspellchecker over a word list. Numbers typed into the report before the last wording edit are the usual way a report contradicts its attachment.

## Pitfalls

- Do not ship markdown or the title line in the body; the LinkedIn editor shows both literally. This applies to the first pass; a revision brief that orders a headline on line 1 is applied as written, see Revisions.
- Do not compress the article to feed-post length on your own; the 3,000-character cap belongs to feed posts. Compress only when he says the piece does not fit, or when he asks for a post.
- Do not leave CORRECTED FROM THE OUTLINE out of the report; it is what makes the article defensible when someone re-checks the outline's dates.
- Do not email the article text in the message body; the files are the delivery.
- Do not delete the scratch dir before the session ends; a revision round edits the shipped file.
