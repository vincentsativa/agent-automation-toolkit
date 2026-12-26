import os

OUT = "/data/workspace/chatbot-run/out/2026-11-02T22-05-48"
PANEL = "/data/home/Desktop/PANEL 2026-11-02"
DATE = "2026-11-02"
REPORT = os.path.join(PANEL, "WINDOWS SELECTION REPORT 2026-11-02.txt")

ORDER = [
    ("gemini", "Gemini"),
    ("chatgpt", "ChatGPT"),
    ("grok", "Grok"),
    ("muse", "Muse"),
    ("deepseek", "DeepSeek"),
]

def body(path):
    with open(path) as f:
        txt = f.read()
    parts = txt.split("\n---\n", 1)
    out = parts[1] if len(parts) == 2 else txt
    return out.strip()

lines = []
A = lines.append
A("PANEL REPORT " + DATE)
A("=" * 80)
A("ARTICLE OUTLINE PANEL - PHANTOM BYTE")
A("")
A("Date: " + DATE)
A("Panel folder: " + PANEL)
A("Bot output folder: " + OUT)
A("Bot answers collected by: instabox Hermes (Linux), Chrome bot harness")
A("")
A("BOTS THAT ANSWERED (5): Gemini, ChatGPT, Grok, Muse, DeepSeek")
A("BOTS THAT DID NOT ANSWER: none")
A("")
A("Collection notes:")
A("- Grok failed on the first run (CDP error: session with given id not found)")
A("  and was retried once with BOTS_ONLY=grok; the retry succeeded, so its")
A("  answer is included below.")
A("- DeepSeek states in its own answer that it could not browse")
A("  articles.phantom-byte.com and judged against the brief and the outlines'")
A("  own cross-references. That caveat is preserved verbatim.")
A("")
A("=" * 80)
A("BOT ANSWERS (VERBATIM)")
A("=" * 80)

for key, label in ORDER:
    path = os.path.join(OUT, key + ".md")
    if key == "grok":
        retry = "/data/workspace/chatbot-run/out/2026-11-02T22-20-38/grok.md"
        if not os.path.exists(path) and os.path.exists(retry):
            path = retry
    if not os.path.exists(path):
        A("")
        A("-" * 80)
        A("BOT: " + label)
        A("-" * 80)
        A("MISSING - no answer file produced.")
        continue
    A("")
    A("-" * 80)
    A("BOT: " + label)
    A("Source: " + path)
    A("-" * 80)
    A(body(path))
    A("")

A("=" * 80)
A("WINDOWS HERMES SELECTION REPORT (VERBATIM)")
A("=" * 80)
A("")
with open(REPORT) as f:
    A(f.read().strip())
A("")
A("=" * 80)
A("VERDICT")
A("=" * 80)
A("")
A('Winner: Outline #1, "Your Safety Monitor Is Announcing Itself: The Timing')
A('Leak That Tells the Model It Is Being Watched" (AI Security / AI Engineering).')
A("")
A("The panel is unanimous. All five bots - Gemini, ChatGPT, Grok, Muse and")
A("DeepSeek - independently picked Outline 1 as the best next article. No bot")
A("dissented, and no bot hedged between two picks.")
A("")
A("Why it wins, in plain English:")
A("1. It is the only one of the three that adds a new layer instead of")
A("   deepening an argument already published. It asks what happens when the")
A("   monitoring infrastructure itself becomes an input the model can read,")
A("   which none of the 239 published notes cover. The site has policy gates,")
A("   independent second opinions and a monitorability ladder; it does not have")
A("   a note on the monitor leaking through its own timing.")
A("2. It ships a named, reusable procedure: the four-step Monitor Transparency")
A("   Audit. Named rubrics are what answer engines lift and cite. Outline 3's")
A("   headline metric, cost per merged PR, is borrowed from an MIT Technology")
A("   Review piece, so the citable framework would not be Phantom Byte's own.")
A("3. The evidence is fresh and specific - arXiv 2610.40946, 2610.40939 and")
A("   2610.40758, with hard numbers (34 to 41 percentage points of compliance")
A("   gain from banning frequent opening tokens) - but the thesis outlives the")
A('   papers. Security panic decays; "your observation path is an input"')
A("   keeps earning citations.")
A("4. It feeds the starved security spine. The last AI Security note was")
A("   2026-10-16, a 17-day gap, while the last eight published notes carry no")
A("   Security piece at all and run 3 Infrastructure, 2 Engineering, 2")
A("   Industry, 1 Research.")
A("5. Timing and deal-news risk are lowest. Outline 2 rests on a $115 billion")
A("   all-stock acquisition plus a seller's $550 billion TAM figure that must")
A("   be disclaimed. Outline 3 rests on an Anthropic internal-usage number")
A("   priced at list, not cash spend, a caveat every bot flagged.")
A("")
A("Where the panel disagreed: nowhere on the pick. The only disagreement was")
A("on emphasis. ChatGPT asked that randomized timing jitter NOT be presented as")
A("a proven fix, only as a mitigation that must itself be tested against")
A("adaptive inference, and that the piece carry a separate trace-provenance")
A("requirement - keep harness-prefilled tokens, prompt edits and intervention")
A("metadata distinct from model-generated reasoning. DeepSeek asked for the")
A('thesis line "Observation is not passive infrastructure" early enough to be')
A("the lifted snippet, and the closer kept verbatim as a standalone pull-quote.")
A("Both requests should be honoured in the draft; neither changes the pick.")
A("")
A("Outline 2 (Marvell/Lumentum copper wall) is the recommended follow-up, while")
A("the deal is still the reference event. Outline 3 (inference as payroll) is")
A("last: highest overlap with the cost and token spine already published and")
A("the same S-1 document used on 2026-10-29.")
A("")
A("Writing order: 1, then 2, then 3.")
A("")
A("END OF PANEL REPORT")

text = "\n".join(lines) + "\n"
dest = os.path.join(PANEL, "PANEL REPORT " + DATE + ".txt")
with open(dest, "w") as f:
    f.write(text)
print("WROTE", dest, len(text), "chars")
