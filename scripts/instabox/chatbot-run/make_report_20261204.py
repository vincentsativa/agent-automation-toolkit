#!/usr/bin/env python3
import os, re, sys

PANEL = "/data/home/Desktop/PANEL 2026-12-04"
OUT1 = "/data/workspace/chatbot-run/out/2026-12-04T21-50-41"
OUT2 = "/data/workspace/chatbot-run/out/2026-12-04T22-06-59"
DATE = "2026-12-04"

def read(p):
    with open(p, encoding="utf-8", errors="replace") as f:
        return f.read().strip()

sel = read(os.path.join(PANEL, "WINDOWS SELECTION REPORT 2026-12-04.txt"))

def strip_header(md):
    # remove the "# bot / URL: / Setup: / Attach: / Answer chars:" preamble, keep the answer
    parts = md.split("\n---\n", 1)
    return parts[1].strip() if len(parts) > 1 else md

bots = [
    ("Gemini", os.path.join(OUT1, "gemini.md"), "answered"),
    ("ChatGPT", os.path.join(OUT2, "chatgpt.md"), "answered (second attempt)"),
    ("Muse", os.path.join(OUT1, "muse.md"), "answered"),
    ("DeepSeek", os.path.join(OUT1, "deepseek.md"), "answered"),
    ("Grok", os.path.join(OUT2, "grok.md"), "NO ANSWER"),
]

verdict = """VERDICT

BEST OUTLINE TO WRITE NEXT:
outline1-march-2027-post-quantum-certificate-deadline.txt
"March 15, 2027: The Chrome Certificate Cutoff That Will Stop Your Agent Pipeline Cold"

The panel went 3 to 1 for outline 1. ChatGPT, Muse and DeepSeek all picked it. Gemini
picked outline 2. Grok returned no answer at all.

WHY OUTLINE 1 WINS ON AUTHORITY

It opens ground the archive does not already own. Muse checked the live sitemap (281 URLs,
278 articles, newest #271 published the same day) and found no piece covering certificate
chains, post-quantum migration, ECDSA, TLS or ML-KEM. ChatGPT found the same gap while
noting the adjacent pieces, The Inference Stack Trust Boundary and Bel-0 Encrypted LLM
Cost, which give the new piece a foundation to build on rather than repeat.

That makes it an extension of existing authority into a new engineering layer, which is
what an authority site needs. Outline 2 re-treads the local-inference cluster the archive
published on December 4 (#271, "54% of On-Device Agent VRAM Isn't Weights"). Outline 3
extends the benchmark-distrust cluster the archive already owns (#251, #240, #267).

WHY OUTLINE 1 WINS ON GEO/SEO

It carries a hard external date a reader can act on (March 15, 2027), a named framework
that AI engines can extract and quote (THE CHAIN INVENTORY), and named standards to
anchor the answer (CNSA 1.0, hybrid ML-KEM / X25519MLKEM768, Merkle Tree Certificates).
It targets a high-intent query set, "will my service calls break after the Chrome
certificate change", that almost nobody is answering yet. Date plus mechanism plus
checklist is the shape that gets cited in AI answers.

It also ties into two of the week's largest stories, the encryption letter that moved
Bitcoin and Anthropic's lattice finding, which helps distribution without making the
article a news post.

WHERE THE PANEL DISAGREED

Gemini picked outline 2, arguing the archive's strength is inference and memory
architecture and that the 748B-on-one-4090 run is the strongest continuation of that
thesis. The argument is real but it loses on timing: #271 landed December 4 with the same
"VRAM is not the wall" argument, so the piece would arrive as a repeat with a single-lab
benchmark as its hook.

One caution from ChatGPT that the article must respect: Chrome's trust store and the
trust stores used by service-to-service clients are not the same thing. The piece has to
say which chains actually stop validating on March 15, 2027, and which internal clients
are unaffected, or the headline overpromises an outage the announcement does not
establish. That precision is the article's credibility.

WHAT TO DO WITH THE OTHER TWO

Outline 2 goes second, once the certificate piece is out. It is not date-bound and its
proof-of-work numbers are the strongest in the drop. Outline 3 goes third: longest shelf
life, least urgency, and its central number (a detection percentage) is missing from the
source, as Muse flagged.

Grok did not answer. It returned a rate-limit page on both attempts ("High Demand. Please
try again soon, or upgrade for higher priority access"), then "Grok is experiencing
issues." So the panel is four voices, three for outline 1 and one for outline 2.
"""

parts = []
parts.append("=" * 78)
parts.append("ARTICLE OUTLINE PANEL REPORT")
parts.append("=" * 78)
parts.append("")
parts.append("Date:       " + DATE)
parts.append("Folder:     " + PANEL)
parts.append("Panel size: 5 bots launched, 4 answered, 1 did not")
parts.append("")
parts.append("Answered:")
parts.append("  Gemini    - answered (first run)")
parts.append("  ChatGPT   - answered (second attempt; first attempt failed with")
parts.append("              'no plain file input found' before the prompt was sent)")
parts.append("  Muse      - answered (first run)")
parts.append("  DeepSeek  - answered (first run)")
parts.append("")
parts.append("Did not answer:")
parts.append("  Grok      - rate-limited on both attempts; no answer captured")
parts.append("")
parts.append("Votes: outline 1 -> ChatGPT, Muse, DeepSeek. outline 2 -> Gemini.")
parts.append("")
parts.append("=" * 78)
parts.append("BOT ANSWERS (VERBATIM)")
parts.append("=" * 78)

for name, path, note in bots:
    parts.append("")
    parts.append("-" * 78)
    parts.append("BOT: " + name + "  (" + note + ")")
    parts.append("-" * 78)
    parts.append("")
    if path and os.path.exists(path):
        body = strip_header(read(path))
        if name == "Grok":
            parts.append("No answer was produced. The page text captured was the echoed")
            parts.append("prompt plus the rate-limit notice, reproduced verbatim below:")
            parts.append("")
            # keep only the tail after the prompt echo
            idx = body.find("Show more")
            if idx > 0:
                body = body[idx:]
            parts.append(body)
        else:
            parts.append(body)
    else:
        parts.append("No answer file was produced.")

parts.append("")
parts.append("=" * 78)
parts.append("WINDOWS HERMES SELECTION REPORT (VERBATIM)")
parts.append("=" * 78)
parts.append("")
parts.append(sel)
parts.append("")
parts.append("=" * 78)
parts.append("VERDICT")
parts.append("=" * 78)
parts.append("")
parts.append(verdict)

report = "\n".join(parts) + "\n"

rp = os.path.join(PANEL, "PANEL REPORT " + DATE + ".txt")
with open(rp, "w", encoding="utf-8") as f:
    f.write(report)
print("WROTE", rp, len(report), "chars")

with open("/data/workspace/chatbot-run/verdict_body.txt", "w", encoding="utf-8") as f:
    f.write(verdict)
print("WROTE verdict_body.txt", len(verdict))
