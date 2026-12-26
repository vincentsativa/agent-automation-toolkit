import os, smtplib, mimetypes
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.application import MIMEApplication

PANEL = "/data/home/Desktop/PANEL 2026-11-01"
REPORT = os.path.join(PANEL, "PANEL REPORT 2026-11-01.txt")

env = {}
for line in open("/data/home/.hermes/.env", encoding="utf-8"):
    line = line.strip()
    if not line or line.startswith("#") or "=" not in line:
        continue
    k, v = line.split("=", 1)
    env[k.strip()] = v.strip().strip('"').strip("'")

ADDR = env["EMAIL_ADDRESS"]
PWD = env["EMAIL_PASSWORD"]
HOST = env.get("EMAIL_SMTP_HOST", "smtp.ionos.com")
PORT = int(env.get("EMAIL_SMTP_PORT", "587"))

full = open(REPORT, encoding="utf-8").read()
verdict = full.split("VERDICT\n" + "=" * 70, 1)[1].strip()
verdict_body = verdict

email2_body = (
    "Read the attached panel report on the three outlines for articles.phantom-byte.com, "
    "then decide for yourself whether the selected outline is the best one for the site.\n\n"
    "After you have read it, message Vinny on Telegram and tell him whether you agree with "
    "the pick. If you would write a different outline, say which one and why.\n\n"
    "Context: this panel run was a pipeline verification, and the three attached outlines were "
    "placeholder test files rather than real outlines. Take that into account when you judge "
    "the pick, and say so plainly if the honest answer is that no outline should be written "
    "from this input.\n"
)

def send(to, subject, body):
    msg = MIMEMultipart()
    msg["From"] = ADDR
    msg["To"] = to
    msg["Subject"] = subject
    msg.attach(MIMEText(body, "plain", "utf-8"))
    with open(REPORT, "rb") as f:
        part = MIMEApplication(f.read(), _subtype="plain")
    part.add_header("Content-Disposition", "attachment",
                    filename="PANEL REPORT 2026-11-01.txt")
    msg.attach(part)
    s = smtplib.SMTP(HOST, PORT, timeout=45)
    s.starttls()
    s.login(ADDR, PWD)
    s.send_message(msg)
    s.quit()
    print("SENT", to, "|", subject)

send("hello@phantom-byte.com", "ARTICLE PANEL 2026-11-01 - best next outline", verdict_body)
send("[REDACTED_EMAIL]", "Read the panel report and tell Vinny what you think", email2_body)
