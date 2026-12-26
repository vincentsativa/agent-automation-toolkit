import re, sys
from spellchecker import SpellChecker

spell = SpellChecker()
# sanity check the checker itself
assert spell.unknown("teh receve".split()), "checker self-test failed"

def check(path):
    txt = open(path, encoding="utf-8").read()
    words = [w.lower() for w in re.findall(r"[A-Za-z][A-Za-z']+", txt)]
    unk = sorted(spell.unknown(words))
    print(f"{path}: {len(words)} words, {len(unk)} flagged")
    print(" ", ", ".join(unk))

for p in sys.argv[1:]:
    check(p)
