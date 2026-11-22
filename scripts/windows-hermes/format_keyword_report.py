# -*- coding: utf-8 -*-
# format_keyword_report.py
# ---------------------------------------------------------------
# Deterministic formatter for PhantomByte keyword research reports.
#
# Repairs the defect class that shipped in Article 193's report:
#   1. the title/date/article/author header collapsed onto one over-width line
#   2. ragged separator widths (64-char rule against 80-char rules)
#   3. dash rules used as section underlines instead of "=" rules
#   4. sections opened by a rule with no closing rule
#   5. "--" used as punctuation where a colon belongs
#   6. an orphaned "URL:" label left dangling above its link
#
# It also UNWRAPS the prose: every paragraph and every list item becomes ONE
# physical line, so the reader's editor soft-wraps it to the full window
# width. Hard-wrapping at a fixed column is why these reports kept rendering
# as text occupying only half the page.
#
# It never merges or drops content: the run prints a content-integrity check.
#
# Usage:  python format_keyword_report.py <in.txt> <out.txt>
# ---------------------------------------------------------------
import re
import sys

FULL = "=" * 80
URL_RE = re.compile(r"^https?://")
HEADER_FIELD_RE = re.compile(r"(Article: |Author: |Article \d+$)")
ITEM_RE = re.compile(r"^\d+\.\s")
BULLET_RE = re.compile(r"^[-*]\s")
FIELD_RE = re.compile(r"^(Date|Article|Author):")
ARTNUM_RE = re.compile(r"^Article \d+$")


def is_eq_rule(line):
    s = line.strip()
    return len(s) >= 4 and set(s) == set("=")


def is_rule(line):
    s = line.strip()
    return len(s) >= 4 and (set(s) == set("=") or set(s) == set("-"))


def is_title_like(line):
    return (
        line.strip() != ""
        and line == line.lstrip()
        and not URL_RE.match(line)
        and not line[:1].isdigit()
        and line[:1] not in "-*"
    )


def split_header(lines):
    """Split collapsed header fields back onto their own lines."""
    expanded = []
    for ln in lines:
        if ln.startswith(("Date:", "Article:", "Author:")):
            for p in re.split(r"(?=" + HEADER_FIELD_RE.pattern + ")", ln):
                if p.strip():
                    expanded.append(p.strip())
        else:
            expanded.append(ln)
    fixed = []
    for ln in expanded:
        m = re.match(r"^(Author: .*?)\s+(Article \d+)$", ln)
        if m:
            fixed.append(m.group(1))
            fixed.append(m.group(2))
        else:
            fixed.append(ln)
    return fixed


def unwrap_block(lines):
    """Join a paragraph or list block into one physical line per item, so the
    reader soft-wraps it to the full width of its window."""
    items = []
    for x in lines:
        s = x.strip()
        starts = bool(
            ITEM_RE.match(s)
            or BULLET_RE.match(s)
            or URL_RE.match(s)
            or FIELD_RE.match(s)
            or ARTNUM_RE.match(s)
        )
        if starts and items:
            items.append([x])
        elif items:
            items[-1].append(x)
        else:
            items.append([x])

    out = []
    for it in items:
        if URL_RE.match(it[0].strip()):
            out.extend(y.strip() for y in it)
            continue
        first = it[0]
        indent = len(first) - len(first.lstrip())
        out.append(" " * indent + " ".join(y.strip() for y in it))
    return out


def normalize(path_in, path_out):
    step = open(path_in, encoding="utf-8").read().replace("\r\n", "\n").split("\n")
    step = [l.rstrip() for l in step]

    # 1. Every separator rule becomes a single 80-char "=" rule.
    step = [FULL if is_rule(l) else l for l in step]

    # 2. A rule that OPENS a section gets its closing rule under the title.
    out = []
    for i, ln in enumerate(step):
        out.append(ln)
        if ln != FULL:
            continue
        prev_blank = (i == 0) or (step[i - 1].strip() == "")
        if not prev_blank:
            continue
        nxt = step[i + 1] if i + 1 < len(step) else ""
        under = step[i + 2] if i + 2 < len(step) else ""
        if is_title_like(nxt) and under != FULL:
            out.append(FULL)
    step = out

    # 3. No stray blank line between an opening rule and its title.
    out = []
    for i, ln in enumerate(step):
        if ln.strip() == "" and out and is_eq_rule(out[-1]):
            rest = [x for x in step[i + 1:] if x.strip() != ""]
            if rest and is_title_like(rest[0]):
                continue
        out.append(ln)
    step = out

    # 4. A closing rule must be followed by a blank line when body text comes
    #    next, so the prose forms its own block and can be unwrapped. An
    #    opening rule (title follows, then another rule) gets no blank.
    out = []
    for i, ln in enumerate(step):
        out.append(ln)
        if ln == FULL and i + 1 < len(step):
            nxt = step[i + 1]
            under = step[i + 2] if i + 2 < len(step) else ""
            if nxt.strip() != "" and under != FULL:
                out.append("")
    step = out

    # 5. Every header field on its own line.
    head_end = next((i for i, l in enumerate(step) if l == FULL), len(step))
    step = split_header(step[:head_end]) + step[head_end:]

    # 5. A "URL:" label glued to the front of a link is dropped.
    step = [re.sub(r"^(\s*)URL:\s*(https?://\S+)$", r"\1\2", l, flags=re.I)
            for l in step]

    # 6. An orphaned "URL:" label above its link is dropped, as is a trailing
    #    "URL:" on a text line.
    out = []
    for i, ln in enumerate(step):
        nxt = step[i + 1] if i + 1 < len(step) else ""
        if ln.strip().upper() == "URL" and URL_RE.match(nxt.strip()):
            continue
        if nxt.strip() == "" and i + 2 < len(step) and URL_RE.match(step[i + 2].strip()):
            if ln.strip().upper() == "URL":
                continue
        out.append(re.sub(r"\s+URL:$", "", ln))
    step = out

    # 7. Proper punctuation: " -- " and "--" become ": ".
    step = [l.replace(" -- ", ": ").replace("--", ": ") for l in step]

    # 8. UNWRAP. Blocks that hold a rule (section frames and the header) stay
    #    as they are; every other block collapses to one line per item.
    blocks = []
    cur = []
    for ln in step:
        if ln.strip() == "":
            blocks.append(cur)
            cur = []
        else:
            cur.append(ln)
    blocks.append(cur)

    rebuilt = []
    for b in blocks:
        if not b:
            rebuilt.append([])
        elif any(is_eq_rule(x) for x in b):
            rebuilt.append(b)
        else:
            rebuilt.append(unwrap_block(b))

    step = [ln for b in rebuilt for ln in (b + [""])]

    # 9. Each bare URL takes the content-column indent of the nearest
    #    preceding list item, so links line up under their own entry.
    out = []
    last_indent = 0
    for ln in step:
        m = re.match(r"^(\s*)(\d+\.)\s", ln)
        if m:
            last_indent = len(m.group(1)) + len(m.group(2)) + 1
        out.append(" " * last_indent + ln.strip() if URL_RE.match(ln.strip()) else ln)
    step = out

    # 10. Blank-line hygiene: one blank maximum, none at the end, one
    #     trailing newline.
    out = []
    for ln in step:
        if ln.strip() == "" and out and out[-1].strip() == "":
            continue
        out.append(ln)
    while out and out[-1].strip() == "":
        out.pop()
    out.append("")

    text = "\n".join(out)
    open(path_out, "w", encoding="utf-8").write(text)
    return text


def validate(path):
    text = open(path, encoding="utf-8").read()
    lines = text.split("\n")
    problems = []
    for n, ln in enumerate(lines, 1):
        if is_eq_rule(ln) and len(ln.strip()) != 80:
            problems.append("line %d has a %d-char rule" % (n, len(ln.strip())))
        if ln.strip() and set(ln.strip()) == set("-") and len(ln.strip()) >= 4:
            problems.append("line %d still has a dash rule" % n)
        if ln != ln.rstrip():
            problems.append("line %d has trailing whitespace" % n)
    if "--" in text:
        problems.append("'--' present")
    if "\u2014" in text:
        problems.append("em dash present")
    for n in range(len(lines) - 1):
        if is_eq_rule(lines[n]) and is_eq_rule(lines[n + 1]):
            problems.append("lines %d-%d are two rules in a row" % (n + 1, n + 2))
        if lines[n].strip().upper() == "URL" and URL_RE.match(lines[n + 1].strip()):
            problems.append("line %d is an orphaned URL label" % (n + 1))
    return problems


def token_multiset(text):
    """Content fingerprint: words plus every URL, ignoring layout only."""
    text = re.sub(r"^=+$", " ", text, flags=re.M)
    text = text.replace("--", " ")
    return sorted(re.findall(r"[A-Za-z0-9][A-Za-z0-9\-\./%_@]*", text))


if __name__ == "__main__":
    src, dst = sys.argv[1], sys.argv[2]
    before = token_multiset(open(src, encoding="utf-8").read())
    normalize(src, dst)
    after = token_multiset(open(dst, encoding="utf-8").read())
    probs = validate(dst)
    lines = open(dst, encoding="utf-8").read().split("\n")
    print("wrote", dst)
    print("lines: %d, longest prose line: %d chars (soft-wraps in the reader)"
          % (len(lines), max((len(l) for l in lines if not is_eq_rule(l)), default=0)))
    lost = [t for t in before if t not in after]
    gained = [t for t in after if t not in before]
    print("content check: %d tokens in, %d out, lost=%d gained=%d"
          % (len(before), len(after), len(lost), len(gained)))
    if lost:
        print("  LOST SAMPLE:", lost[:15])
    if gained:
        print("  GAINED SAMPLE:", gained[:15])
    if probs:
        print("PROBLEMS:")
        for p in probs:
            print(" -", p)
    else:
        print("clean: 80-char rules, no dash rules, no '--', no em dash, "
              "prose unwrapped for full-width display")
