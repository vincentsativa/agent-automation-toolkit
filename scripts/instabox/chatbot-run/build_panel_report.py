import os

OUT1 = "/data/workspace/chatbot-run/out/2026-12-20T21-53-11"
OUT2 = "/data/workspace/chatbot-run/out/2026-12-20T22-05-21"
OUT3 = "/data/workspace/chatbot-run/out/2026-12-20T22-06-56"
PANEL = "/data/home/Desktop/PANEL 2026-12-20"

def rd(p):
    with open(p, encoding="utf-8") as f:
        return f.read().strip()

def body(path, name):
    txt = rd(path)
    # drop the metadata header block up to the first '---' separator
    if "\n---\n" in txt:
        txt = txt.split("\n---\n", 1)[1].strip()
    return txt

gemini = body(f"{OUT1}/gemini.md", "gemini")
chatgpt = body(f"{OUT1}/chatgpt.md", "chatgpt")
muse = body(f"{OUT2}/muse.md", "muse")
grok = body(f"{OUT3}/grok.md", "grok")
report_win = rd(f"{PANEL}/WINDOWS SELECTION REPORT 2026-12-20.txt")

verdict = """VERDICT

BEST NEXT OUTLINE: outline1-texas-85-percent-demand-floor.txt, "Your Idle GPUs Now Pay 85% of Peak: Texas Rewrote the Data Center Power Bill".

Why: judged on authority plus GEO/SEO visibility, outline 1 wins. The power and cost-per-hour spine already pulls the site's strongest measured demand. ai-power-bottleneck-800-vdc.html logged 516 impressions at position 12.87 in the last 28 days with zero clicks, and tokens-per-watt-ai-factory-grid-flexibility.html logged 182 impressions at 23.86 with zero clicks. Both are zero-click pages sitting on the exact spine outline 1 extends, so a stronger piece there is the most direct route to clicks. Outline 1 also hands answer engines a named, liftable formula (Minimum-Demand Cost per Billable GPU-Hour, the 0.85 demand floor, the 2.125x worked multiplier) with a live proof case in the PUCT 5-0 vote. Formula plus regulatory fact plus proof case is the shape AI engines quote. It deepens AI Infrastructure, the site's best-performing category (6,898 impressions, 18 clicks in 28 days), rather than opening a cluster with no measured query demand.

PANEL DISAGREEMENT: the panel split 2 to 2, and the disagreement is on outline 2. Gemini and Grok picked outline 1, matching the Windows Hermes selection report; ChatGPT and Muse picked outline2-asr-prompt-language-19-9-percent.txt (ASR prompt language ablation). All four bots agreed outline3-vendor-policy-switch-no-sla.txt is the weakest of the batch. The case for outline 2 is real: the archive has zero ASR or transcription notes across 293 URLs, and the Prompt Language Ablation Matrix is a durable measurement framework. What it lacks is measured demand. No query in the 28-day or 90-day Search Console pull contains ASR, speech recognition, transcription, WER, whisper or STT, and the single voice page has 13 impressions. Write outline 2 second, when the framework can be published without competing for a top slot against the site's strongest existing query cluster."""

parts = []
parts.append("ARTICLE OUTLINE PANEL REPORT")
parts.append("Date: 2026-12-20")
parts.append("Panel folder: /data/home/Desktop/PANEL 2026-12-20")
parts.append("Outlines reviewed:")
for o in sorted(os.listdir(PANEL)):
    if o.startswith("outline") and o.endswith(".txt"):
        parts.append("  " + o)
parts.append("")
parts.append("Bots that answered: gemini, chatgpt, grok (after one retry; first run hit the grok sign-up wall), muse (after one retry; first run hit a muse login wall)")
parts.append("Bots that did not answer: deepseek (skipped, not signed in at chat.deepseek.com)")
parts.append("Votes: outline1 - gemini, grok.  outline2 - chatgpt, muse.  outline3 - none.")
parts.append("")
parts.append("=" * 70)
parts.append("")

def section(name, txt):
    parts.append(f"===== {name.upper()} =====")
    parts.append("")
    parts.append(txt)
    parts.append("")
    parts.append("-" * 70)
    parts.append("")

section("gemini", gemini)
section("chatgpt", chatgpt)
section("muse", muse)
section("grok", grok)
section("windows hermes selection report", report_win)
section("verdict", verdict)

out = "\n".join(parts).rstrip() + "\n"
dest = f"{PANEL}/PANEL REPORT 2026-12-20.txt"
with open(dest, "w", encoding="utf-8") as f:
    f.write(out)
print("WROTE", dest, len(out))

body_path = "/data/workspace/chatbot-run/verdict_body.txt"
with open(body_path, "w", encoding="utf-8") as f:
    f.write(verdict + "\n")
print("WROTE", body_path, len(verdict))
