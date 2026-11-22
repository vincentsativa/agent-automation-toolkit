---
name: scanned-document-verification
description: "Use when transcribing scanned/image-only documents."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [ocr, scanned-documents, transcription, verification, contracts, legal, financial]
    category: productivity
    related_skills: [pdf, document-to-action-items, research-source-standards]
---

# Scanned Document Verification

Transcribe an image-only document and assert its terms only after each load-bearing term survives a second, independent read. The failure mode this skill exists to prevent is a confident, fluent, wrong transcription: vision models emit plausible boilerplate and one-digit errors that no reasoning step downstream can catch.

## When to Use

- `read_file` on a PDF returns `NeedsOcrError` / "all pages need OCR", or text extraction is empty while the pages clearly contain text.
- Any scan that will be quoted, explained, totaled, or acted on: contracts, certificates, statements, court filings, deeds, insurance and annuity documents.
- NOT for PDFs with a live text layer (use the `pdf` skill) and NOT for pure data extraction with no assertion afterward.

## Procedure

### 1. Confirm there is no text layer

```bash
python -c "import fitz; d=fitz.open(r'C:/path/doc.pdf'); print(d.page_count); print([len(p.get_text().strip()) for p in d])"
```

All zeros plus visible text means image-only. On Windows, `pdftotext` (MiKTeX, on PATH) returns empty for scans and `pdfimages` needs poppler extras; PyMuPDF rasterizes correctly and is the reliable path. Never report an empty extraction as "no content".

### 2. Render pages to a native-path scratch directory

```bash
python -c "import fitz; d=fitz.open(r'C:/path/doc.pdf')
for i,p in enumerate(d): p.get_pixmap(dpi=170).save(rf'C:/Users/<u>/AppData/Local/Temp/scan/p{i+1}.png')"
```

150-170 DPI renders body text legibly. Use `$LOCALAPPDATA/Temp/...` on Windows and forward-slash native paths when a native tool reads them. Keep the PNGs for later crop re-reads instead of re-rendering.

### 3. Transcribe one page per vision call

Batch two `vision_analyze` calls per turn. Ask for verbatim text and, where the page has tables, every cell.

### 4. Re-read every load-bearing term at crop resolution

Re-call `vision_analyze` on the same PNG with `region=[x1, y1, x2, y2]` in original-image pixel coordinates and require character-exact agreement with pass one. Load-bearing means any figure, date, name, account/certificate number, rate, deadline, or clause that the answer turns on. A crop keeps full resolution, so small print and table cells become reliable.

### 5. Corroborate the term across the document

A term is asserted only when independent statements elsewhere agree: defined-terms sections, a section heading, a disclosure clause, or a parallel table that is deliberately worded differently. Prefer agreement between differently-worded clauses over repetition of one clause. Name the corroborating clauses in the answer so the reader can check the reasoning.

### 6. Compute, never estimate

Totals, payment counts, date spans, ages, and per-period sums go through python in `terminal`, not mental arithmetic. Show the derivation table.

### 7. Answer shape

Lead with the direct answer to the question asked, then the structure (a table for parallel facts: parties, dates, amounts, tranches), then the clauses that prove it. When the user challenges a reading, re-read the document at crop resolution and state plainly what you found, plus what would have to be wrong for the opposite reading to hold. No preamble, no hedging, no em dashes.

### 8. Domain reading notes

For personal legal or financial instruments, explain in plain terms what pays, how much, how often, to whom, starting and stopping when, and what is guaranteed versus contingent. Distinguish the two clocks explicitly whenever a term has both a period-certain floor and a life contingency, and state that the guarantee is a floor that a death cannot reduce, only a death after the guaranteed date ends it.

## Pitfalls

- **Vision models invent plausible boilerplate.** Marginal text (fax headers, page stamps) gets read as page numbers, and a repeated form header can be emitted from memory of the template rather than from the pixels. Anchor every quoted number in a crop re-read before it reaches the answer.
- **One-digit errors are invisible in fluent output.** A DOB, certificate number, or payment amount off by one passes every downstream reasoning step. Re-read the crop; do not reason about whether the number "makes sense" instead.
- **Treat any assertion as unverified after one pass if it carries money, an obligation, or a deadline.** The user asking "are you sure?" is a signal to re-read, not to restate.
- **Region crops return `scale_note` framing and descriptive commentary** ("this appears to be..."). Take the text, discard the commentary, and do not let it contaminate the reply.
- **A large crop can time out.** Retry once, then raise DPI and crop smaller rather than abandoning the verification.
- **Label the source.** Say the text was transcribed by vision and note any field that could not be read clearly. Do not present a transcription as a native text-layer extraction.
- **Two tables on one page can describe the same money with different rules.** Compare headings and closing sentences between parallel tables; the difference in wording is usually the operative distinction.

## Verification

- [ ] Page count and image-only status confirmed programmatically.
- [ ] Every number, date, name, and identifier in the answer came from a crop re-read, not from pass one alone.
- [ ] Every asserted term has at least one differently-worded corroborating clause, named in the answer.
- [ ] All arithmetic produced by python, with the derivation shown.
- [ ] Unreadable or ambiguous fields disclosed rather than smoothed over.

## Related

The `pdf` skill owns PDF mechanics (its bundled `references/ocr-extraction.md` covers marker-pdf for bulk OCR). The `document-to-action-items` skill owns turning verified content into cited obligations. This skill owns getting the text right in the first place.
