import os

DATE = "2026-12-09"
PANEL = "/data/home/Desktop/PANEL 2026-12-09"
RUNS = {
    "gemini": "/data/workspace/chatbot-run/out/2026-12-09T21-51-45",
    "chatgpt": "/data/workspace/chatbot-run/out/2026-12-09T22-05-03",
    "grok": "/data/workspace/chatbot-run/out/2026-12-09T21-51-45",
    "muse": "/data/workspace/chatbot-run/out/2026-12-09T21-59-54",
    "deepseek": "/data/workspace/chatbot-run/out/2026-12-09T21-51-45",
}
OUT = os.path.join(PANEL, "PANEL REPORT %s.txt" % DATE)


def raw(bot):
    p = os.path.join(RUNS[bot], bot + ".md")
    if not os.path.exists(p):
        return ""
    t = open(p, encoding="utf-8").read()
    parts = t.split("\n---\n", 1)
    return (parts[1] if len(parts) > 1 else t)


def clean_gemini(t):
    i = t.find("Gemini said")
    if i != -1:
        t = t[i + len("Gemini said"):]
    return t.strip()


def clean_chatgpt(t):
    i = t.find("ChatGPT said:")
    # take the LAST "ChatGPT said:" occurrence (earlier one is the echoed prompt)
    j = t.rfind("ChatGPT said:")
    if j != -1:
        t = t[j + len("ChatGPT said:"):]
    k = t.find("Is this conversation helpful")
    if k != -1:
        t = t[:k]
    k = t.find("ChatGPT can make mistakes")
    if k != -1:
        t = t[:k]
    lines = []
    for ln in t.split("\n"):
        ln = ln.replace("\t", "").strip()
        if ln:
            lines.append(ln)
    out = []
    for ln in lines:
        if ln == "Show more":
            continue
        out.append(ln)
    return "\n".join(out).strip()


def clean_grok(t):
    i = t.find("1. BEST OUTLINE")
    if i != -1:
        t = t[i:]
    k = t.find("37 sources")
    if k == -1:
        k = t.find("Fast\nGrok finished responding")
    if k != -1:
        t = t[:k]
    return t.strip()


def clean_deepseek(t):
    i = t.find("BEST OUTLINE:")
    if i != -1:
        t = t[i:]
    return t.strip()


report = open(os.path.join(PANEL, "WINDOWS SELECTION REPORT %s.txt" % DATE), encoding="utf-8").read().strip()

bodies = [
    ("GEMINI (gemini.google.com, default mode)", clean_gemini(raw("gemini"))),
    ("CHATGPT (chatgpt.com, Think mode)", clean_chatgpt(raw("chatgpt"))),
    ("GROK (grok.com)", clean_grok(raw("grok"))),
    ("DEEPSEEK (chat.deepseek.com, DeepThink)", clean_deepseek(raw("deepseek"))),
]

muse_raw = raw("muse")
muse_note = (
    "Muse returned no usable answer. Three attempts were made. The first run (21:51) produced "
    "no answer text at all, only the sidebar. The retry at 21:59 answered about a different set "
    "of outlines (skill-selection, prompt-sandbox, Ergo) because the side chat had carried over "
    "48,000 characters of earlier conversation. The retry at 22:05 and a third isolated run at "
    "22:09 were still showing \"Checking sitemap\" when the answer pane was scraped, so only the "
    "sidebar history was captured. Muse is reported as missing rather than guessed at."
)

d = []
d.append("PANEL REPORT " + DATE)
d.append("=" * 72)
d.append("")
d.append("Date: 2026-12-09")
d.append("Folder: " + PANEL)
d.append("Bot run: /data/workspace/chatbot-run/out/2026-12-09T21-51-45 (main),")
d.append("         retries in 2026-12-09T21-59-54, 2026-12-09T22-05-03, 2026-12-09T22-09-23")
d.append("Model of the panel: five bots asked the same prompt with the three outlines attached")
d.append("and the live site open.")
d.append("")
d.append("BOTS THAT ANSWERED")
d.append("-" * 72)
for name, _ in bodies:
    d.append("  " + name)
d.append("")
d.append("BOT THAT DID NOT ANSWER")
d.append("-" * 72)
d.append("  MUSE (muse.ai) - no usable answer after one retry plus a second re-run.")
d.append("  " + muse_note)
d.append("")
d.append("")

for name, text in bodies:
    d.append("=" * 72)
    d.append("BOT: " + name)
    d.append("=" * 72)
    d.append("")
    d.append(text if text else "(no text captured)")
    d.append("")
    d.append("")

d.append("=" * 72)
d.append("WINDOWS HERMES SELECTION REPORT (verbatim)")
d.append("=" * 72)
d.append("")
d.append(report)
d.append("")
d.append("")

d.append("=" * 72)
d.append("VERDICT")
d.append("=" * 72)
d.append("")
d.append("Write outline 1 next: outline1-agent-identity-revocation-graph.txt,")
d.append("\"Every AI Agent Now Gets Its Own Identity. Revoke One and Find Out What Breaks\". Target")
d.append("note #277, AI Security.")
d.append("")
d.append("The panel split three to one. ChatGPT, Grok and DeepSeek all picked outline 1 and gave")
d.append("the same reason in different words: it is the one outline that turns a vendor")
d.append("announcement into an engineering artifact of your own. THE REVOCATION GRAPH comes with")
d.append("five named fields, one traversal question (\"list every live credential that can reach")
d.append("resource X\") and one reproducible kill test. That shape is what AI engines extract and")
d.append("quote verbatim, and almost nobody has written the answer to that query yet. The")
d.append("Workload Authorization Grant is days old, so the piece earns citations while the")
d.append("question is new and keeps them for years, because revocation is not a news event.")
d.append("")
d.append("It also sits one layer above material you already own without repeating it. Note #172")
d.append("is the permission boundary, Note #265 is the five step shutdown runbook, and this is the")
d.append("identity record and the proof of revocation. ChatGPT sharpened that further with a")
d.append("point the outline itself should absorb: separate authorization edges (what a live")
d.append("credential can reach) from execution edges (what it actually touched). Without that")
d.append("split the graph confuses history with authority.")
d.append("")
d.append("Gemini disagreed and picked outline 2, the session bill. Its argument is real: the")
d.append("archive is deepest on harness and cost mechanics, the 51 percent figure is a hard")
d.append("number, and a session level billing model is quotable. It loses on timing. Note #276")
d.append("published today in the same spine on the harness swap, so outline 2 tomorrow reads as")
d.append("one topic written twice. Keep it for December 13.")
d.append("")
d.append("Outline 3 is the weakest of the three on the same test. Distribution and the three")
d.append("gates is industry analysis, not architecture, and the CMA matter is an investigation")
d.append("with interim measures, which dates fast. No bot ranked it first. It still earns a slot")
d.append("after outline 1, since the AI Industry spine has been idle since October 31.")
d.append("")
d.append("The Windows Hermes selection report reached the same conclusion independently, on the")
d.append("same grounds, and added the archive counts that back it: six existing slugs touch")
d.append("credentials or shutdown and none covers per agent identity records or the traversal")
d.append("query. That is the gap.")
d.append("")

text = "\n".join(d)
open(OUT, "w", encoding="utf-8").write(text)
print(OUT, len(text), "chars")
