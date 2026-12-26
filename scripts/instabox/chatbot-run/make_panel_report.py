import re, os, textwrap

SRC = "/data/workspace/chatbot-run/out/2026-11-01T19-15-12"
PANEL = "/data/home/Desktop/PANEL 2026-11-01"
DATE = "2026-11-01"
OUT = os.path.join(PANEL, f"PANEL REPORT {DATE}.txt")

def body(name):
    raw = open(os.path.join(SRC, name + ".md"), encoding="utf-8").read()
    # everything after the first '---' separator line
    parts = raw.split("\n---\n", 1)
    txt = parts[1] if len(parts) > 1 else raw
    return txt.strip()

def clean_chatgpt(txt):
    # drop the echoed prompt + UI chrome, keep the answer itself
    i = txt.find("ChatGPT said:")
    if i != -1:
        txt = txt[i + len("ChatGPT said:"):]
    j = txt.find("ChatGPT can make mistakes")
    if j != -1:
        txt = txt[:j]
    # collapse the pasted table's tab/newline noise into readable lines
    lines = []
    for ln in txt.split("\n"):
        ln = ln.replace("\t", "").strip()
        if ln:
            lines.append(ln)
    return "\n".join(lines).strip()

def clean_plain(txt):
    lines = [ln.rstrip() for ln in txt.split("\n")]
    out = []
    for ln in lines:
        if ln.strip() == "" and out and out[-1] == "":
            continue
        out.append(ln)
    return "\n".join(out).strip()

bodies = {
    "ChatGPT (chatgpt.com, Think mode)": clean_chatgpt(body("chatgpt")),
    "Grok (grok.com)": clean_plain(body("grok")),
    "Muse (muse.ai)": clean_plain(body("muse")),
}

report = open(os.path.join(PANEL, "WINDOWS SELECTION REPORT 2026-11-01.txt"), encoding="utf-8").read().strip()
outlines = {f: open(os.path.join(PANEL, f), encoding="utf-8").read().strip()
            for f in sorted(os.listdir(PANEL)) if f.startswith("outline")}

doc = []
doc.append("PANEL REPORT " + DATE)
doc.append("=" * 70)
doc.append("")
doc.append("Date: 2026-11-01")
doc.append("Panel folder: " + PANEL)
doc.append("Bot run: /data/workspace/chatbot-run/out/2026-11-01T19-15-12")
doc.append("")
doc.append("Bots that answered: ChatGPT, Grok, Muse")
doc.append("Bots that did not answer: Gemini (failed - CDP tab lost, error '-32001 Session with")
doc.append("  given id not found'; the current bots.mjs no longer lists a gemini bot, so the")
doc.append("  one retry attempt returned an empty run), DeepSeek (optional in the runner, skipped).")
doc.append("")
doc.append("NOTE ON INPUTS: the three attached files are pipeline-verification placeholders,")
doc.append("not article outlines. The Windows selection report is likewise a test report.")
doc.append("This run verified the pipeline end to end; it did not compare real outlines.")
doc.append("")
doc.append("THE THREE INPUT FILES (verbatim)")
doc.append("-" * 70)
for k, v in outlines.items():
    doc.append(f"{k}:")
    doc.append("  " + v)
doc.append("")
doc.append("")
for name, text in bodies.items():
    doc.append("=" * 70)
    doc.append("ANSWER: " + name)
    doc.append("=" * 70)
    doc.append("")
    doc.append(text)
    doc.append("")
doc.append("=" * 70)
doc.append("WINDOWS HERMES SELECTION REPORT (verbatim)")
doc.append("=" * 70)
doc.append("")
doc.append(report)
doc.append("")
doc.append("=" * 70)
doc.append("VERDICT")
doc.append("=" * 70)
doc.append("")
doc.append("No outline wins. There is nothing to write next from these three files, because none")
doc.append("of them is an outline. outline1, outline2 and outline3 each hold one sentence saying")
doc.append("they are pipeline verification files. That is the whole input.")
doc.append("")
doc.append("Two of the three bots (ChatGPT and Muse) refused on exactly that ground: they read the")
doc.append("live archive first, described what a citable next piece would need, and declined to")
doc.append("invent a comparison against empty files. Grok picked outline1 anyway.")
doc.append("")
doc.append("The panel disagreed here, and it is worth naming. Grok's pick is not a judgment of")
doc.append("content, it is a tie-break on file order dressed up as reasoning about the site's")
doc.append("archive. Nothing in outline1 distinguishes it from outline2 or outline3: same one")
doc.append("line, same byte count to within a word. Grok's 'why this one' paragraph is accurate")
doc.append("about articles.phantom-byte.com and says nothing about outline1. The Windows Hermes")
doc.append("selection report is a third position again, naming outline2 'for test purposes', which")
doc.append("is the same arbitrary tie-break by another route. Three answers, no shared evidence,")
doc.append("which is what an empty input produces.")
doc.append("")
doc.append("Judged on authority and GEO/SEO visibility, the only defensible move is not to publish")
doc.append("from this input. An article built from a placeholder outline would either be invented")
doc.append("on the spot or be a duplicate of something already in the 240-note archive, and AI")
doc.append("engines cite specific claims with numbers and named rubrics, not filler.")
doc.append("")
doc.append("All three bots converged, unprompted, on the same bar for the real next piece: a named")
doc.append("framework or contract an engine can quote in one line, one primary measurement with the")
doc.append("setup stated, the failure conditions where it stops working, and a clear gap in the")
doc.append("existing coverage. That convergence is the useful output of this run.")
doc.append("")
doc.append("Next step: put the three real outlines in the panel folder and run the panel again.")
doc.append("")

open(OUT, "w", encoding="utf-8").write("\n".join(doc))
print(OUT, os.path.getsize(OUT), "bytes")
