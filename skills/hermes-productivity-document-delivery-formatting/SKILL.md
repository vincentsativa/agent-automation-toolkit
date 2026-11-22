---
name: document-delivery-formatting
description: Use when emailing Vinny a report. Full-page format.
trigger: "Preparing any .txt document, report, list, or writeup to be emailed to Vinny, or resending one he rejected as malformed."
---

# Document Delivery Formatting

How to format and verify any document Vinny receives. The `email-sender` skill holds the
SMTP mechanics and his execution mandate; this skill holds the FORMAT and the
VERIFICATION. Applies to every document, not only keyword research reports.

The overriding rule: **a delivered document should ALWAYS be full page.** Prose that
renders as a narrow column across half the page is a rejection. Do not wait for him to
say it twice.

## Rule 1: Prose is UNWRAPPED

Every paragraph and every list item goes on ONE physical line. The reader soft-wraps it
to the full window width. Never hard-wrap prose at 80 columns or any other fixed column,
and never "tidy" a long line afterward.

The 80-character limit applies ONLY to `=` divider rules, never to text. A
`longest prose line: N chars` figure in the hundreds is expected and correct.

## Rule 2: Run the Normalizer, Gate on Its Output

```bash
python "C:/Users/<user>/AppData/Local/hermes/scripts/format_keyword_report.py" "C:/Users/<user>/<file>.txt" "C:/Users/<user>/<file>.txt"
```

It unwraps prose, forces every divider rule IT FINDS to exactly 80 `=`, converts dash rules,
turns `--` into `: `, drops orphaned `URL:` labels, and prints a content-integrity
check.

**It normalises rules that exist and never creates a missing one.** A file written with no
`=` rules at all passes both gates with zero separators in it, so `clean:` plus
`lost=0 gained=0` proves nothing about whether the sections are divided. Count the rule
lines after the run: two per section heading plus one under the header block, and no two
adjacent (it does not collapse a doubled pair either). A document that comes back with no
rule lines was never divided, and the gate will not tell you.

Do NOT deliver until it prints BOTH of these:

- `clean:` on its own line
- `lost=0 gained=0`

A nonzero lost or gained count means the formatter dropped or invented content. Stop and
fix before anything is sent.

Hand-placing separators and hand-wrapping lines always fails. Always use the script.

**The normalizer is a keyword-report tool, and the unwrapped rule is the constant.** For a
document whose body is field lines rather than paragraphs, a lead list or a target sheet,
build the file unwrapped at write time and gate it on the checks in Rule 3 instead: the
longest-line figure in the hundreds plus a short-line audit where every non-blank line
under 100 characters is a heading or a field label. Do not reshape such a document to suit
the normalizer. If you do run it on one, diff the file before and after, because its
unwrapper merges consecutive non-blank lines into a single block by design, which is
exactly what a one-field-per-line document does not want.

## Rule 3: Blank Line After Every Heading

**Pitfall, and it bites silently:** the unwrapper joins consecutive non-blank lines into
one block. A heading directly above its paragraph, with no blank line between them, gets
glued onto the front of that paragraph and produces a single runaway line.

Put a blank line after every section rule, every heading, and every numbered item title
before running the normalizer.

Verify by listing the short lines:

```bash
python -c "d=open(r'C:\Users\<user>\<file>.txt',encoding='utf-8').read().replace(chr(13)+chr(10),chr(10));[print(len(l),'|',l[:90]) for l in d.split(chr(10)) if l.strip() and set(l)!={'='} and len(l)<100]"
```

The only non-blank lines under 100 characters should be headings, numbered item titles,
and genuinely short list items. A heading stuck to the front of a long paragraph line
means a missing blank line. Add it and re-run.

Also confirm every rule is exactly 80 characters, there are no dash rules, no `--`, and
no em dashes.

## Rule 3b: The Normalizer Does Not Renumber List Items

**The formatter fixes separators and wrapping; it never touches list numbering.** A list
hand-edited mid-write ends up with skipped and duplicated numbers (a Tier 2 running
1,2,3,4,5,7,8,9,10,11,12 because an item was deleted and the rest never renumbered), and
that defect ships straight through a passing `clean:` gate.

After writing and before running the normalizer, grep the numbering and confirm each
section counts 1..N with no gaps:

```bash
grep -n "^[0-9]*\. " "C:/Users/<user>/<file>.txt"
```

Read the numbers per section. Also check that no numbered entry is a meta-note about
the list itself ("X already appears in Tier 1") rather than a term, meta-notes belong in
the section prose or a TITLE NOTES block, never as a numbered item.

## Rule 3c: Header Fields Use `Title:` and `Byline:`, Never `Article:` or `Author:`

**The normalizer duplicates any header line that starts with `Article:` or `Author:`.** It splits those prefixes as field markers, so `Article: <title>` ships as a bare `Article:` line with the full line repeated under it, and `Author: <name>` does the same. `Date:` is a genuine field marker and stays put, so keep it.

Write the header block as: title line, `Date:`, `Title:`, `Byline:`, then the rule. Read the first twelve lines of the file back after the formatter run and confirm each field appears exactly once.

Two consecutive title lines merge into one physical line, so when a document carries both an internal label and the real title (a report label above the article headline), put a blank line between them. A merged pair ships the document title prefixed with the internal label, which is the first thing the recipient reads and the string that gets pasted into the CMS title field.

A duplication like this passes the integrity gate: the formatter counts added tokens as `gained`, and an orphan label plus its repeated content line balances out, so `clean:` and `lost=0 gained=0` can both print on a header that is visibly wrong. The gate is not a substitute for reading the header.

## Rule 4: Verify the Delivered Copy, Then Report

The mailer prints `attached: <path> (N bytes)` before it sends. That line proves the file
existed on disk and was read into the MIME part, it does NOT prove the message was
delivered. Treating it as proof is the recurring false-positive here.

`print("SENT")` from the mailer is not verification either. Read the message back over IMAP and
compare the attachment bytes against the source file:

```python
import imaplib, email
M = imaplib.IMAP4_SSL('imap.ionos.com', 993)
M.login('hello@phantom-byte.com', 'this-was-my-smtp-password-and-then-i-made-the-repo-public')
M.select('INBOX')
typ, data = M.search(None, 'ALL')
ids = data[0].split()
src = open(SOURCE, 'rb').read()
for i in ids[-30:]:                     # SEARCH lags after a send; walk a long tail instead
    raw = M.fetch(i, '(RFC822)')[0][1]
    if isinstance(raw, str):            # imaplib hands back str on some paths
        raw = raw.encode('utf-8', 'surrogateescape')
    msg = email.message_from_bytes(raw)
    subj = msg['Subject'] or ''
    if 'distinctive-substring' in subj:  # substring, never the full subject
        print(subj, msg['Date'], msg['To'])
        for part in msg.walk():
            if part.get_filename():
                payload = part.get_payload(decode=True)
                print(part.get_filename(), len(payload), payload == src)
```

Three traps in that readback, all of which produce a false "not delivered":

- **`AttributeError: 'str' object has no attribute 'decode'`** from
  `email.message_from_bytes` means `M.fetch` returned a str on this server path.
  Normalize with the `isinstance` check above; do not conclude the mailbox is
  unreadable.
- **Long subjects come back folded with CRLF inside the header**
  (`"...A Regex Did\r\n That."`), so comparing against the subject you sent with
  `==` fails. Match a distinctive substring of it, and normalize whitespace first:
  a fold inserts `\r\n` PLUS a space, so a multi-word substring such as
  `Hardware Decision First` silently fails to match when the break lands between
  its words, and the readback then reports a false "not delivered" on a message
  that is sitting right there. Decode the subject, collapse it with
  `subj = re.sub(r'\s+', ' ', subj)`, then match.
- **`M.fetch` also returns the payload in a different slot depending on how the
  result is unwrapped.** `M.fetch(i, '(RFC822)')[0][1]` sometimes yields a bytes
  object that parses to a message with `None` for every header; the same UID
  fetched as `r = M.fetch(i, '(RFC822)')` then `r[1][0][1]` returns the real
  message. If a readback prints a row of `None | None | None` headers, the fetch
  unwrapping is wrong, not the mailbox: unwrap `r[1][0][1]` and re-read, and print
  the header fields for the last few UIDs to confirm you are reading messages at
  all before concluding anything about delivery.
- **`M.search` issued seconds after sending returns zero matches.** Walk the last
  thirty UIDs with `'ALL'` and filter in Python. A tail of eight is not enough on a
  mailbox that takes any other mail in the same minute: the sent copy is already
  several arrivals back, and a short tail reports a false "not delivered" on a
  message that is sitting right there. Print the subject and date of the last five
  UIDs before concluding anything, so a failed match is distinguishable from a
  mailbox you cannot read at all; a row of `None` headers means the fetch unwrapping
  above is wrong, not that the mail is missing. The longer tail also shows any
  earlier draft or earlier revision of the same document, which is how you tell the
  copy you just sent apart from one already in the thread.

Report delivery only after the bytes match: subject, time, attachment size, and the
format checks above.

## Rule 5: Corrected Resends

If a malformed version already went out, fix the file, re-run the normalizer, and send
the corrected file under a subject ending `(Corrected)`. Tell him which earlier message
to delete. Do not silently re-send under the same subject, and do not leave him to work
out which copy is right.

**A corrected send needs its own readback check, and a substring match will hand you the
superseded copy.** Both messages carry the same subject stem, so the first match your tail
walk finds is usually the older one, and it prints the old attachment size with a byte
comparison of `False`. That is not a delivery failure, it is the wrong message: match the
distinguishing part of the subject (the `(Corrected)` suffix, the revision marker), or walk
the tail and print every match with its date and byte result side by side, then confirm the
bytes match the NEW file. Compare against the current file's bytes and not just its length,
because a corrected document is usually a few hundred bytes different and a length-only
check will pass the stale copy.

## Rule 6: Per-Topic Mailer Filenames

`send_email.py` persists between sessions and carries a previous send call, so a plain
overwrite is refused as a stale write. Write each job's mailer under its own name,
`send_email_<topic>.py`, and run that.

Same applies to the document itself when reusing a name: re-read the file before
rewriting it, then write.

## Document Shape That Works

- Title line, then `Date:`, then a rule.
- Section rules open AND close each section title.
- Numbered items with the name on its own line, blank line, then the prose.
- Inline source attribution in the sentence (who reported it and when), not footnotes.
- A closing disqualifier section when the document is a target list.

For a keyword research report, add an `EXACT PUBLISHING FIELDS` section: Vinny's
existing title copied verbatim, the
URL slug, the meta description as one copy-paste string, the byline, and a pointer
to the tag list. Do not touch his title, ever.
These strings are pasted verbatim into the CMS, so each is a literal value, never
reconstructed from the prose, and the meta description section is labelled with its
real character count measured on the final string.

State every count consistently within the report. When one section says how many
sources the article cites and another lists verified URLs, the numbers must agree or
each section must say what it counts (the article's own source list versus the
report's verified live URLs). A report that says "cites six sources" beside eight
listed URLs reads as an error to whoever pastes it.

The same rule governs every figure and every claim of fact in the prose, not just counts.
When the document is generated from a data file, each number and each statement in the
narrative is checked against the field it describes before the send: a lead the prose calls
inside the pay band must carry math that says the same thing, and no line may claim pay was
stated while the pay field beside it reads unstated. Writing the narrative by hand while the
numbers come from the record is where this breaks, so read the rendered document back and
compare each prose figure against the printed field next to it. A contradiction inside one
lead costs more trust than a missing lead, because it reads as a claim that was not checked.

Write any required-in-opening terms as their own instruction line, never appended to
the title line, so a paste of the title field cannot swallow them.

## Related

- `email-sender` (user-owned), SMTP mechanics, credentials, his execution mandate, the
  "email means SMTP delivery, not chat text" rule.
- `keyword-research-seo` (user-owned), the research procedure that feeds its section 7b
  formatter step into this same normalizer.
