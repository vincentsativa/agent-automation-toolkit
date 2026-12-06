---
name: news-story-research
description: Use when Vinny asks for news story details or a claim.
---

# News Story Research

Fact-first procedure for "tell me the details of this story" / "what did X say and when" jobs, including stories arriving as screenshots or voice notes.

## Procedure

1. Read the input (image description, audio transcript, headline) and pull out the named people, the claim, and the gap to fill (who / what / when / where).
2. Fire TWO `web_search` calls in ONE turn, from different angles: query A is subject + claim keywords (e.g. `Comer Ilhan Omar indicted fraud prediction`), query B is subject + event/context keywords (e.g. `Comer Omar welfare fraud oversight investigation statement`). Parallel searches catch outlets that phrase the event differently.
3. Build the answer from the cross-section of results, in this order: what was said (verbatim quotes), when and where it was said (venue + date), then context that frames it (procedural facts: warrants, subpoenas, grand juries, prior committee actions).
4. Cross-check dates across outlets. When outlets disagree on a date (air date vs. publication date), report the majority dating AND the discrepancy in one clause. Never silently pick one.
5. Separate the layers explicitly: confirmed procedural facts > direct quotes > attributed reports ("per AP, a person briefed said...") > predictions/allegations. Name which layer each claim is in.
6. State what does NOT exist yet: no charges filed, no evidence provided by the speaker, subject denies wrongdoing, no repo/price/date announced. This is part of the answer, not hedging.
7. Finish with the AGENTS.md closing line.

## Rules

- No editorializing, no side-taking, no "this matters because" commentary. His stated value in this class is facts without bias: he bypasses media bias and does not want model bias substituted for it. A quote with a timestamp and a docket event either happened or it did not; that is the register to write in.
- Predictions are labeled as predictions. "Comer predicts an indictment" is not "Omar will be indicted."
- Speaker confidence is not evidence. When a public figure makes a claim without presenting evidence, say so in one line.
- Follow-up turns on the same story are conversational: he restates his read, you restate it back with the reasoning it implies. No re-searching, no re-verifying his statements (see vinny-direct-response, Conversations Are Not Audits).

## Pitfalls

- Lead with the answer the question literally asks (what he said / when / where), then context. A story-details question answered with background-first structure buries the deliverable.
- Bias lives in selection and framing, not in quotes and dates. The fix for a suspected-slanted source is more primary quotes and dates, not counter-argument.
- One outlet's framing is a claim, not the fact. Attribute every framing ("Newsweek reports...", "per the unsealed records...").