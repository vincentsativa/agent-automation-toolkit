import os, re, smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.application import MIMEApplication
from email.utils import formatdate

ENV = {}
with open(os.path.expanduser("~/.hermes/.env")) as f:
    for line in f:
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        ENV[k.strip()] = v.strip().strip('"').strip("'")

ADDR = ENV["EMAIL_ADDRESS"]
PWD = ENV["EMAIL_PASSWORD"]
HOST = ENV.get("EMAIL_SMTP_HOST", "smtp.ionos.com")
PORT = int(ENV.get("EMAIL_SMTP_PORT", "587"))

PANEL = "/data/home/Desktop/PANEL 2026-11-02"
REPORT_PATH = os.path.join(PANEL, "PANEL REPORT 2026-11-02.txt")
DATE = "2026-11-02"

raw = open(REPORT_PATH).read()
m = re.search(r"\n=+\nVERDICT\n=+\n", raw)
assert m, "verdict header not found"
verdict_body = raw[m.end():].strip()
if verdict_body.endswith("END OF PANEL REPORT"):
    verdict_body = verdict_body[: -len("END OF PANEL REPORT")].rstrip()

assert "Winner: Outline #1" in verdict_body, "verdict extraction failed"


def send(to, subject, body_text):
    msg = MIMEMultipart()
    msg["From"] = ADDR
    msg["To"] = to
    msg["Subject"] = subject
    msg["Date"] = formatdate(localtime=True)
    msg.attach(MIMEText(body_text, "plain"))
    with open(REPORT_PATH, "rb") as f:
        part = MIMEApplication(f.read(), _subtype="octet-stream")
    part.add_header("Content-Disposition", "attachment",
                    filename="PANEL REPORT " + DATE + ".txt")
    msg.attach(part)
    s = smtplib.SMTP(HOST, PORT, timeout=45)
    s.starttls()
    s.login(ADDR, PWD)
    s.send_message(msg)
    s.quit()
    print("SENT ->", to, "|", subject)


send("hello@phantom-byte.com",
     "ARTICLE PANEL " + DATE + " - best next outline",
     verdict_body)

body2 = (
    "Read the attached panel report for " + DATE + ".\n\n"
    "Five AI models (Gemini, ChatGPT, Grok, Muse, DeepSeek) reviewed three candidate\n"
    "article outlines for articles.phantom-byte.com and the full report also contains\n"
    "the Windows Hermes selection report that ranked them.\n\n"
    "Your job:\n"
    "1. Read the attached PANEL REPORT " + DATE + ".txt in full, including the\n"
    "   verbatim bot answers and the Windows Hermes selection report.\n"
    "2. Decide whether the selected outline is genuinely the best one for\n"
    "   articles.phantom-byte.com, judged on authority plus GEO/SEO visibility.\n"
    "3. Message Vinny on Telegram (chat id 5626210018) and tell him whether you\n"
    "   agree with the pick. If you would write a different outline, name which\n"
    "   one and say why.\n"
)

send("[REDACTED_EMAIL]",
     "Read the panel report and tell Vinny what you think",
     body2)

open(os.path.join(PANEL, ".report-sent"), "w").write("sent " + DATE + "\n")
print("MARKED .report-sent")
