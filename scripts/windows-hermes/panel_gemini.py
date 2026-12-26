#!/usr/bin/env python3
"""Gemini-only panel question for the local fallback (box down).

  python panel_gemini.py copy            build the question (panel_prompt.txt + the three
                                         outlines inline) and put it on the Windows clipboard
  python panel_gemini.py save FILE       write the clipboard text to FILE (the Gemini answer)

Run with no arguments for the default of copy.
"""
import datetime
import json
import os
import subprocess
import sys
from pathlib import Path

STATE_DIR = os.environ.get("PANEL_STATE_DIR") or r"C:\Users\<user>\AppData\Local\hermes\state"
RUN_DIR = os.path.join(STATE_DIR, "chatbot-run")
PROMPT_FILE = os.path.join(RUN_DIR, "panel_prompt.txt")
QUESTION_FILE = os.path.join(RUN_DIR, "gemini_question.txt")


def build_question():
    question = Path(PROMPT_FILE).read_text(encoding="utf-8").strip()
    outlines = []
    state = Path(STATE_DIR) / f"panel_{datetime.date.today().isoformat()}.json"
    if state.exists():
        outlines = json.loads(state.read_text(encoding="utf-8")).get("outlines", [])
    if not outlines:
        raise SystemExit("no outlines in " + str(state))
    return question


def ps(cmd):
    r = subprocess.run(["powershell", "-NoProfile", "-Command", cmd], capture_output=True, text=True, timeout=60)
    if r.returncode != 0:
        raise SystemExit("clipboard command failed: " + (r.stderr or "").strip()[:300])


def copy():
    text = build_question()
    Path(QUESTION_FILE).write_text(text, encoding="utf-8")
    quoted = QUESTION_FILE.replace("'", "''")
    ps(f"Set-Clipboard -Value (Get-Content -Raw -Encoding UTF8 '{quoted}')")
    back = subprocess.run(["powershell", "-NoProfile", "-Command",
                           f"(Get-Clipboard -Raw).Length"], capture_output=True, text=True, timeout=60)
    print("GEMINI_QUESTION_COPIED chars=" + str(len(text)) + " clipboard_chars=" + (back.stdout or "").strip())
    return 0


def save(dest):
    quoted = str(dest).replace("'", "''")
    ps(f"Set-Content -Path '{quoted}' -Value (Get-Clipboard -Raw) -Encoding UTF8")
    n = Path(dest).stat().st_size
    print("GEMINI_ANSWER_SAVED " + str(dest) + " bytes=" + str(n))
    return 0 if n > 40 else 1


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "copy"
    if cmd == "copy":
        return copy()
    if cmd == "save" and len(sys.argv) > 2:
        return save(sys.argv[2])
    raise SystemExit("usage: panel_gemini.py [copy | save FILE]")


if __name__ == "__main__":
    sys.exit(main())
