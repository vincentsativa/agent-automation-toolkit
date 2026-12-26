import os, json, smtplib, datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.application import MIMEApplication
from pathlib import Path

OUT = Path("/data/workspace/chatbot-run/out/2026-11-05T22-00-33")
PANEL = Path("/data/home/Desktop/PANEL 2026-11-05")
DATE = "2026-11-05"
REPORT = PANEL / f"PANEL REPORT {DATE}.txt"

status = json.loads((OUT / "status.json").read_text())
bots = ["gemini", "chatgpt", "grok", "muse", "deepseek"]
answered, missing = [], []
for b in bots:
    f = OUT / f"{b}.md"
    if f.exists() and f.stat().st_size > 200:
        answered.append(b)
    else:
        missing.append(b)

def bot_answer(b):
    txt = (OUT / f"{b}.md").read_text()
    # keep the model's answer verbatim; strip only the scraper metadata preamble
    marker = "\n---\n"
    if marker in txt:
        return txt.split(marker, 1)[1].strip()
    return txt.strip()

VERDICT = """VERDICT

Write Outline 2 next: "KV Cache Memory Safety: The 37 Bugs Your GPU Sanitizer Cannot See" (outline2-kv-cache-memory-safety-kvguard.txt, AI Infrastructure).

The panel split 3 to 2. ChatGPT, Muse and DeepSeek picked Outline 2. Gemini and Grok picked Outline 1 (the Tool Health Snapshot piece). Outline 3 got no votes. The Windows selection report also picked Outline 2, so the pick is a four to two majority across the whole bench.

Why Outline 2 wins on authority and on GEO/SEO visibility:

1. It opens a pillar instead of extending a serial. Every panelist who picked it landed on the same fact: the site already owns KV cache economics, eviction, session affinity and turn boundaries, but has nothing on KV cache memory safety. The selection report verified this against the live sitemap: 252 URLs, zero sanitizer, allocator, vLLM, SGLang or paged slugs. That is a real gap in the archive, not an outline's own claim about itself. An empty shelf on a topic you already half own is the cheapest authority available.

2. It produces a named pattern plus a quotable, self-contained number. Shadow Block Check plus five bug classes plus "29 of 29 historical bugs, 8 new, zero false positives, 3.0 and 7.4 percent TPOT overhead" survives being lifted out of context. That shape is what AI engines quote back, and it answers six concrete engineering queries that Outline 1 does not answer.

3. It is the harder engineering claim. Gemini and Grok both argued Outline 1 fits the existing harness spine better. That is precisely its problem. Programmatic Tool Calling ran November 2, the retry ledger ran October 27, and Article 242 publishes today. A fourth link in nine days reads as a sequel, and the selection report's category balance check agrees: AI Infrastructure last ran November 1, AI Engineering ran November 2 and 4.

4. It does not decay. The allocator bug class outlives both vLLM and SGLang. Outline 3's centerpiece number dies with next quarter's earnings call, which is why it placed last with both the selection report and the panel.

Where the panel disagreed: Gemini and Grok voted for Outline 1 and their objection is real, not noise. Outline 1 has the batch's single best number (4,252 ms to 131 ms, a 96.9 percent regret cut) and a tight fit to the harness thesis. The disagreement is about sequencing, not quality. Both dissenting answers are kept verbatim above. Hold Outline 1 one slot behind this one, publish it as the next harness entry, and it reads as a body of work rather than a repeat.

One caution that two panelists raised independently and the report should carry into drafting: the headline says 37 bugs, but the finding is 29 historical bugs plus 8 previously unknown violations found by the tool. Do not imply all 37 were documented production incidents in the wild.
"""

lines = []
lines.append(f"PANEL REPORT {DATE}")
lines.append("=" * 72)
lines.append(f"Date: {DATE}")
lines.append("Folder: /data/home/Desktop/PANEL 2026-11-05")
lines.append("Job: three candidate outlines judged against articles.phantom-byte.com")
lines.append("Prompt: pick the single best next article for authority plus GEO/SEO visibility.")
lines.append("")
lines.append(f"Bots that answered ({len(answered)}): " + ", ".join(answered))
lines.append(f"Bots that did not answer ({len(missing)}): " + (", ".join(missing) if missing else "none"))
lines.append("")
for b in answered:
    st = status["bots"].get(b, {})
    lines.append("")
    lines.append("=" * 72)
    lines.append(f"BOT: {b.upper()}   (status: {st.get('status','?')}, answer chars: {st.get('answer_chars','?')})")
    lines.append("=" * 72)
    lines.append("")
    lines.append(bot_answer(b))
    lines.append("")

lines.append("")
lines.append("=" * 72)
lines.append("WINDOWS HERMES SELECTION REPORT (verbatim)")
lines.append("=" * 72)
lines.append("")
lines.append((PANEL / f"WINDOWS SELECTION REPORT {DATE}.txt").read_text().strip())
lines.append("")
lines.append("")
lines.append("=" * 72)
lines.append(VERDICT.strip())
lines.append("")
report_text = "\n".join(lines)
REPORT.write_text(report_text)
print("REPORT WRITTEN", REPORT, len(report_text), "chars")

# ---- email ----
env = {}
for line in (Path.home() / ".hermes/.env").read_text().splitlines():
    line = line.strip()
    if line and not line.startswith("#") and "=" in line:
        k, v = line.split("=", 1)
        env[k.strip()] = v.strip().strip('"').strip("'")

ADDR = env.get("EMAIL_ADDRESS", "hello@phantom-byte.com")
PWD = env["EMAIL_PASSWORD"]
HOST = env.get("EMAIL_SMTP_HOST") or "smtp.ionos.com"
PORT = int(env.get("EMAIL_SMTP_PORT") or 587)

def send(to, subject, body):
    msg = MIMEMultipart()
    msg["From"] = ADDR
    msg["To"] = to
    msg["Subject"] = subject
    msg.attach(MIMEText(body, "plain", "utf-8"))
    with open(REPORT, "rb") as fh:
        part = MIMEApplication(fh.read(), _subtype="plain")
    part.add_header("Content-Disposition", "attachment", filename=REPORT.name)
    msg.attach(part)
    s = smtplib.SMTP(HOST, PORT, timeout=45)
    s.starttls()
    s.login(ADDR, PWD)
    s.send_message(msg)
    s.quit()
    print("SENT", to, "|", subject)

send("hello@phantom-byte.com", f"ARTICLE PANEL {DATE} - best next outline", VERDICT.strip())

body2 = (
    "Read the attached panel report from today's outline panel for articles.phantom-byte.com.\n\n"
    "It contains five model answers verbatim (Gemini, ChatGPT, Grok, Muse, DeepSeek), the Windows "
    "selection report, and a verdict.\n\n"
    "Decide for yourself whether the selected outline is the best one to write next for "
    "articles.phantom-byte.com. Then message Vinny on Telegram and tell him whether you agree with "
    "the pick. If you would write a different outline instead, say which one and why, with the "
    "reason grounded in what the site already covers.\n\n"
    f"Selected pick: {VERDICT.strip().splitlines()[2]}\n"
)
send("[REDACTED_EMAIL]", "Read the panel report and tell Vinny what you think", body2)

(Path("/data/home/Desktop/PANEL 2026-11-05") / ".report-sent").touch()
print("TOUCHED .report-sent")
