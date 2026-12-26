import re, sys
from spellchecker import SpellChecker
sp = SpellChecker()

assert sp.unknown("teh receve".split()), "checker is not working"

files = [
    "/data/home/Desktop/PANEL 2026-12-04/PANEL REPORT 2026-12-04.txt",
    "/data/workspace/chatbot-run/verdict_body.txt",
]
# also the two email bodies built below
for p in files:
    text = open(p, encoding="utf-8").read()
    words = [w.lower() for w in re.findall(r"[A-Za-z][A-Za-z']+", text)]
    unk = sorted(sp.unknown(words))
    print("===", p)
    print(len(unk), "unknown:", ", ".join(unk))
