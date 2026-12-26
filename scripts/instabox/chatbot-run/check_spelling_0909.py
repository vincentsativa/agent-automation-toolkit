import re, sys
from spellchecker import SpellChecker

spell = SpellChecker()
print("checker:", spell.unknown("teh receve".split()))

for path in sys.argv[1:]:
    text = open(path, encoding="utf-8").read()
    words = [w.lower() for w in re.findall(r"[A-Za-z][A-Za-z']+", text)]
    bad = sorted(spell.unknown(words))
    print("\n==", path, "words:", len(words), "flagged:", len(bad))
    print(", ".join(bad))
