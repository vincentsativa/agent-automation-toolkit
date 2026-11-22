# Reading Google Trends Output (triage rules)

Companion to the extraction mechanics in SKILL.md. Extraction gets the text;
these rules decide what the text means before it goes into a report.

## Poll for the table, never trust the first read

After `wait_for_load()`, the first `js("document.body.innerText")` often
returns the header only: nav, the five query names, and the line
"United States, Past 12 months", roughly 300-400 characters, with no
`Average` row and no weekly table. The table renders a few seconds later.

Poll for the literal string `Average` (or Trends' `enough data` banner, the
correct terminator for a batch where every term is coined) in a short loop
with `time.sleep(2)` before writing anything to disk.

Distinguish the three states by content, not by feel:

| State | What the text contains | Action |
|---|---|---|
| Header-only render | Every query name you submitted, ending at "United States, Past 12 months" | Wait and re-read; the data is coming |
| Rate-limited | ~130 chars, NO query names, an error string | Fresh named session, retry once |
| Error overlay, no table | Query names, then "Oops! Something went wrong" repeated per term, NO `Average` row after polling, body ~400-500 chars | RELOAD the page and wait 30-90s before re-reading. If it still does not render, shrink to 3 terms and retry in a fresh session |
| Loaded | `Average` row + weekly rows + related queries | Parse and write |

**A failed batch is recoverable, and the reload is what recovers it.** The
~400-500 char body (header, filter row, the five term chips, then nothing) is
the signature of a batch that did not render, the data is genuinely absent from
that DOM, so reading harder or reading again from the same page object will not
find it. Reload the page and give the app 30-90 seconds: the same URL frequently
renders the full table on the retry. Treating a failed batch as a permanent loss
and moving on costs you the batch; the reload costs a minute. Read
`document.body.innerText` and check for the literal string `Average` before
concluding either way.

**Cap the reload at two tries, then change the batch, not the session.** Some
combinations never render: two reloads with 35-90s waits each returned the same
header-only shell, while a re-run of four of those five terms beside one new
term rendered the full table on the first attempt. An identical multi-term URL
that has already failed twice tends to fail the identical way, because the
failure rides the request, not the browser. When the second reload does not
produce an `Average` row, swap at least one term out of the combination and run
it as a fresh batch. Keep the replacement batch dominated by terms of comparable
volume to the ones you are re-measuring, or the relative index will floor them.
Every figure that reaches the report must come from a batch that rendered, and
the methodology note must name the combination that never did and say what
happened to its terms.

## A per-term panel error is not a batch failure

The related-query panel and the subregion map are fetched per term, AFTER the
`Average` table. One or two terms in an otherwise fully rendered batch can show
`Oops! Something went wrong` in their own panel while every other term's panel
and the entire weekly table are intact. That is not a failed batch and it does
not invalidate the numbers.

Rule: when the `Average` row and the weekly rows are present, parse them and
write the batch. For the terms whose panel errored, record the related-query
cluster as UNREAD, never as empty. An errored panel and a genuine empty block
look nothing alike in the payload (an empty block is a 200 with `rankedList`
present and every `rankedKeyword` array empty) and they carry opposite verdicts,
so do not let a transient panel error silently downgrade a term to
"no cluster, body use only." Re-read that term's panel later if it matters to a
title decision, and say in the report which terms had unreadable clusters.

## A five-term batch that fails twice needs fewer terms, not another session

"Oops! Something went wrong" has two distinct shapes and they need opposite
responses:

- **Overlay WITH a table underneath.** The page rendered the data before the
error banner. Extract it and keep going; nothing is wrong.
- **Overlay INSTEAD of a table.** Polling never produces an `Average` row and no
weekly rows exist anywhere in the text. The error is real. Do not keep opening
fresh five-term sessions. **Shrink the batch to 3 terms and retry in a fresh
named session**; the reduced batch returns the full table on the first attempt.
A batch size that fails at 5 is not telling you the terms are bad, it is telling
you the request is too wide, so drop the two lowest-value terms and re-run.

Before shrinking, confirm the failure is real by checking for term names: an
overlay-only page still lists every query you submitted, so seeing the names
alongside the error means the URL was accepted and only the data fetch failed.

## A brand token shared with an unrelated consumer product line is a pollution trap

When the article's subject is a vendor product whose short name is also a
consumer product name, the term's related-query block fills with the consumer
product and the volume is inflated by shoppers. Always read the related queries
before treating such a term as a target: DJI Osmo camera products sitting in the
rising queries for an NVIDIA orchestrator, for example, mean a large share of
that volume is camera buyers and a spike week may be entirely unrelated.

Rule: never put the bare shared token in a title or H1. Always qualify with the
vendor name ("NVIDIA OSMO", not "OSMO") or the product's full name, and state
the collision explicitly in the report so the writer cannot revert to the short
form. A `TITLE NOTE` entry naming the collision is the right place for it.

**The same trap catches a MODEL or PAPER NAME.** A short research artifact name
is exactly the kind of token a consumer brand already owns, and the related
queries reveal it immediately: a forecasting model name returning dinosaur-toy
queries, another returning toilet and bidet models. Both are unusable in a
heading despite reading as perfectly reasonable technical terms. Check every
model, paper, and benchmark name for an unrelated owner before promoting it, and
when one is owned, say so and default to body use with the paper name spelled
out and attributed.

**A third collision shape: an incidental same-word SOFTWARE or interface string.**
A clean technical term can share its exact words with an unrelated software
product, and the evidence is not junk consumer queries but an interface string
from that product. A framework name returning a software's own UI text ("you
will find more useful pages in the wiki category or in the pageindex") means a
slice of that term's history belongs to the software, not the AI subject. Read
the Top list for strings that read like product chrome rather than search
phrases: navigation labels, category prompts, and help text are the signature.

Rule: the term survives, the BARE form does not lead a title. Qualify it with its
owner on first use (vendor plus product) and prefer the qualified compound the
related queries actually carry in the heading. Name the collision in TITLE NOTES
with the offending string as evidence, and note that the magnitude is overstated
by the unrelated share.

## A payload with no `term` key is a failed batch, not zero volume

The internal-API extractor returns `[{error: "..."}]` when the explore or
widgetdata call fails. Formatting code that reads `x["term"]` from each entry
prints a row of `None`s for that shape, which reads as "the batch ran and
returned nothing" and invites you to record zeros for live terms. Check for the
`error` key explicitly before treating any batch as data. A batch that returns
the error shape, or all-null terms, while its neighbours in the same session
returned populated payloads, is a transient API failure: re-run it rather than
reporting its terms as zero.

**Read the error TEXT, not just its presence: a parse error carrying HTML is a
rate limit.** The 429 page arrives as an HTML document, so `JSON.parse` throws
and the extractor reports `multiline parse: <html lang="en" ... <title>Error 429
(Bad Request)!!1`. That is a request too wide for that moment: not a dead term,
and not the rotated-token case (a 401 also returns HTML, but there re-running the
SAME batch succeeds, while a 429 needs the batch narrowed). Remedy: shrink the
batch to three terms and re-run in the SAME session. Every term in the failed
batch should already hold a reading from another batch, so the retry confirms
rather than rescues, and the methodology note names the combination that failed.

**An empty related-query block and a failed one have different payloads.** On
the API path a genuine empty block arrives per term as `[{"name": null, "keys":
[]}, {"name": null, "keys": []}]`, a successful response carrying nothing,
while a failure arrives as `[{"error": "..."}]`. Before concluding a term has no
topical cluster, confirm other terms in the SAME call returned populated `keys`
arrays; when they did, the empty array is the term's real state and not a broken
read.

**The third payload shape is a MISSING KEY, and it is the one that reads as a
finished read.** On a two-term related call the response dict can carry a key
for the first term and nothing at all for the second, so the recorded result
exactly resembles a pair that returned one populated cluster and one term you
did not ask about. A missing key is not an empty block and not a failure: the
widget for that term was never populated in the response, so the cluster is
UNREAD and must be re-read. The danger is ordering rather than data, because a
skim of the result file shows a populated dict and looks complete. Before the
browser closes, compare the keys returned against the terms requested for every
pair, and re-read any pair that came back short; a single fresh related call
recovers it. An absent key that reaches the report is reported as an empty
cluster, which downgrades a real term to body-use-only on evidence that was
never collected.

## Strip the control characters before parsing

`document.body.innerText` carries Unicode directional marks `\u202a` and
`\u202c` around table cells. Strip them (`txt.replace('\u202a','').replace('\u202c','')`)
before any regex over the weekly rows, or the line anchors silently miss.

## Parse the Average row and the weekly rows: use the labels as anchors, not line numbers

The `Average` header row and the `Average` data row both begin with the literal
word `Average`, so an anchored regex can read them without depending on how many
nav lines the render happens to emit:

```python
m = re.search(r"x1\t(.+?)\nAverage\t([\d\t]+)", t)
terms = m.group(1).split("\t")          # the five terms, in column order
avgs  = [int(x) for x in m.group(2).split("\t")]
rows  = re.findall(r"([A-Z][a-z]{2} \d{1,2}, \d{4})\t([\d\t]+)", t)
rows  = [(d, [int(x) for x in v.split("\t")]) for d, v in rows]
```

Column index `i` in `terms` maps to column index `i` in each weekly row, so
derive per-term peak week, latest week, and last-four-weeks from that pairing.

Do not match on the bare line `Average` when pulling the term list: the header row
`x1\t...` and the data row share the word, and a looser pattern will bind the
terms to the wrong numbers. Anchor on `x1\t` for the names and on
`Average\t` for the values.

## A batch can render its table with the Average row split off from the names

A term list with no `Average\t` values after the same number of polls is not a
failed load. Distinguish it from the rate-limited state by checking for the term
names: if the names are present, wait and re-read, because the values are
rendering. Only the absence of BOTH names and values signals a rate-limited or
error page.

## Read the related-query block for EVERY term you intend to promote

The related-query block, not the Average number, decides whether a term is
usable as a headline target.

**Pollution disqualifies a term from the H1.** When the rising related queries
are nonsense for the topic ("new york times," "walmart near me," "bread,"
"camping," "fruit," "fitness," "coffee") or the only Top query is a single
off-topic phrase scored 100 with no on-topic cluster behind it, Google has no
coherent topical cluster for that term and its volume is arriving from
unrelated intent. Never build an H1 or a primary target on such a term. Use it
in body copy only, always paired with a disambiguating modifier ("agent queue
release policy," not bare "agent queue"), and state the disqualification
explicitly in the report so the writer does not put a contaminated term in the
title.

Pollution also arrives as a *plausible but wrong* neighboring field, which is
harder to spot than junk queries. Two shapes worth naming: an academic parent
term whose related queries are course material (`knowledge distillation`
returning `semantic segmentation`, `federated learning`, `distilling the
knowledge in a neural network`), the SERP wants ML tutorials, not the security
story; and a security phrase whose related queries are consumer content (`AI
model theft` returning `how to prevent identity theft` at 26), the page would
compete with identity-theft advice. Both terms had respectable volume and were
still unusable in a title. Intent match outranks the number.

**An on-topic specific rising query is the buy signal.** A vendor product name,
a named framework, or a competitor's phrasing going Breakout next to a term
means real search demand exists for exactly that framing. Call these out in the
report beside the term; they are the strongest evidence a term earns an H2.

Definition-seeker related queries ("what is latency," "p95 latency meaning,"
"what is p99 latency") are a different and equally useful signal: the audience
wants the concept explained, so a definition-first paragraph plus a real number
is the structure that wins the citation.

**An EMPTY related-query block is its own signal, distinct from pollution.** The
`relatedsearches` response comes back status 200 with `rankedList` present and
every `rankedKeyword` array empty
(`{"default":{"rankedList":[{"rankedKeyword":[]},{"rankedKeyword":[]}]}}`).
That is not a failed fetch and not a rate-limit: a term carrying a continuous
53-week baseline with no topical cluster behind it is a phrase Google reads as
ordinary English rather than as a topic, so real volume is arriving from an
unrelated context and the block holds nothing on-topic to rank. Confirm the read
is genuine rather than a session artifact by noting that other terms in the SAME
code path returned populated blocks; when they do, treat the empty payload as
the term's actual state.

**When EVERY term in the call returns an empty block, the same-call
comparison proves nothing, so read the raw response body instead.** Fetch one
RELATED_QUERIES widget's `relatedsearches` endpoint and print its `status`
plus the first few hundred characters of the body. A systemic failure arrives
as a non-200 status or an HTML document; a genuine empty arrives as `200`
plus a body of `{"default":{"rankedList":[{"rankedKeyword":[]},
{"rankedKeyword":[]}]}}`. Running that probe on a TWO-term pair is the
decisive test, because bodies that differ inside one call (one empty, one
populated) settle the endpoint's health and the empty term's real state in a
single read. Do not re-session or re-run the whole pass on an all-empty
result before this probe; a broken strip or a drifted tab and a genuinely
clusterless vocabulary look identical in the summary dict, and only the raw
body separates them.

**Expect the majority of terms to legitimately return empty.** A run of 22
related terms returning 3 populated clusters and 19 genuine empties is normal
for niche infrastructure vocabulary, not a broken pass. The terms that do
populate are the ones worth an H2; record the rest as empty with their
own-batch tier and move on.

The verdict depends on whether the term is COINED or is ordinary English:

- **A plain-English phrase with volume and an empty cluster** ("data center
  copper," "GPU utilization," "interconnect power"): qualified body use only,
  never a primary or title target, and say in the report that the volume could
  not be attributed.
- **A phrase coined by the author or a vendor with an empty cluster**: the empty
  block is EXPECTED and is the opportunity, not a disqualification. Google has
  not formed a cluster for a term nobody has used yet. These stay primary
  targets and are usually the flagship. Do not downgrade a coined framework
  just because the block is empty, and do not state the empty block as a reason
  to avoid the title.

Getting this backwards is the costly error in both directions: banning a coined
framework because its cluster is empty, or promoting a plain-English phrase
because its number was high.

**A phrase you believe is coined may already have a live, unowned user.** An
isolated spike or two (a 98 or 100 week against an otherwise flat zero line)
with an EMPTY related-query cluster means someone else has begun using the
phrase but has not built a topical cluster, so Google has not attributed the
intent. It is not virgin coinage: safe for secondary body use and social copy,
unsafe as the flagship term a title is built on, and it belongs in the report
with a watch note, because whoever publishes into it first takes it. Distinguish
it from a true coined term, which reads zero across every week of the year.

**Test the acronym and the spelled-out form as separate terms.** The industry
acronym routinely reads near zero while the expanded phrase carries the volume
(`TTFT` reads Avg 1 flat across 53 weeks against `time to first token` at Avg
26), and the inverse can hold for vendor tooling names. Run both, report which
form carries demand, and use that form in the copy. Do not assume the acronym
is the searched one just because engineers write it that way.

**The same split applies to a HYPHENATED versus SPACED form of one name.** These
are two different queries to Trends and they routinely read nothing alike: a
hyphenated judge term read Avg 39 with 44 nonzero weeks while its spaced form
read zero on every week of the year. Whenever a term's canonical spelling can be
written with or without hyphens, run both, pick the form that carries the volume,
and use that exact form in the copy, the tags, and the headings. Record the
losing form in the report so nobody "corrects" the copy back to it.

**A third split of the same kind: the PREFIXED versus BARE form of one concept,
and it runs in both directions.** `agent harness` carried a real 53-week baseline
with 51 nonzero weeks while `AI agent harness` read roughly a third of it in the
same run, so the AI prefix cost two thirds of the demand rather than adding to
it. The opposite shape is worse because it flatters: `AI agent context
management` read 25.1 in a batch whose other members were dead weight and 0.5
when re-measured beside live terms, while the un-prefixed `agent context
management` held a steady 1.4 to 1.7 across two separate batches. Run both forms
whenever a concept can take a field prefix, take the confirming reading beside
live terms as the tier figure, use whichever form carries the baseline in the
copy, the tags, and the headings, and record the losing form beside the
hyphen/spacing note so an editor does not helpfully add or drop the prefix.

## The Average is a relative index, not a volume, say so, and never compare across batches

Trends' `Average` is a 0-100 relative scale normalized against the highest-volume
term inside that URL's batch. It is not a monthly search count. Two consequences:

1. State this in the report's methodology line, or the reader will read
   "Avg 63" as 63,000 searches.
2. Cross-batch averages are NOT comparable. A term's Average moves depending on
   which other four terms share its URL, so a batch-6 term scoring 54 is not
   "bigger" than a batch-1 term scoring 31. Rank within a batch; describe
   across batches qualitatively ("the highest-volume term in the whole run") -
   unless you chain the batches, which is the next section.

## When you DO need cross-batch magnitudes, chain the batches through shared terms

"Not comparable" is a warning about raw numbers, not a dead end. The relative
index becomes comparable across batches if you BRIDGE them: put a term that
appears in batch A into batch B, read both, and use the ratio to convert one
batch's units into the other's. Chain enough bridges and every term in the run
lands on one scale.

Mechanic: `full53` (sum of the weekly values divided by 53) is directly
comparable BETWEEN TERMS INSIDE THE SAME BATCH, because every member of a batch
shares that batch's normalization. So a shared term's `full53` in batch A against
its `full53` in batch B gives the conversion factor, and applying that factor to
the batch's other members puts them on the same scale. Two extra batches of
calibration reads are worth the wall time on any run drawing terms from more
than one batch.

Rules:

- Pick the bridge deliberately: a term with real volume that appears in two
  batches, in batches whose members are of comparable volume, so the bridge is
  not itself a crushed floor.
- Normalize the final index to ONE named reference term and state that term in
  the methodology line ("normalized so that `policy as code` equals 100"). An
  index with no stated reference cannot be read by anyone else.
- Cross-validate with at least a SECOND bridge before trusting the chain. Two
  independent bridges that agree are a measurement; one bridge is a single point
  of failure.
- The same term returning IDENTICAL `avg`, `peak`, `nz`, and `full53` in two
  different batches is not a coincidence: it means those two batches happen to
  share a normalization scale and can be pooled with no conversion at all. Check
  for this first; it is free.
- A single-term batch is the special case: the lone term self-anchors, its peak
  is forced to 100, and its Average is a SHAPE measure only. Never read a
  batch-of-one number as magnitude, and never compare it to a multi-term batch
  without a bridge. The same self-anchoring happens to the single live member of
  a zero-heavy batch, so a peak of 100 on a term that was merely the largest
  member of a weak batch is a self-anchor artifact and its own-batch number is a
  floor to discard, not a reading.
- ONE calibration batch can carry bridges for SEVERAL primary batches at once:
  include one live term from each batch being bridged, sizing them so no member
  sits an order of magnitude above the others, and the single batch converts the
  whole run onto the reference scale. Validate each bridged batch with a SECOND
  shared term wherever one exists, because a shared term that happens to sit far
  below the batch anchor converts with a floor's precision and the second bridge
  is the only thing that catches it. A bridge that is shared with nothing is a
  batch that cannot be chained at all: put at least one term with real volume in
  every primary batch that overlaps another, or accept that batch reading
  own-batch only and say so in the methodology.

The payoff is that a run of low-volume terms stops looking flat and
indistinguishable. Chained, a term reading a healthy 34.7 own-batch landed at 7.2
against the reference, a second reading 24.7 landed at 5.1, and three terms that
looked alive collapsed to 0.12 or to literal zero, which is the separation the
raw own-batch numbers hide completely.

## A batch with four literal zeros inflates the lone nonzero term

When four of five terms return a flat zero line, the relative index has nothing
to normalize against except the single live term, so that term's peak is forced
to 100 and its Average is inflated far above its real standing. A term reading
Avg 46 in a batch of four zeros read Avg 4 when re-run in a three-term batch
beside two other terms that actually carried volume. The batch-mate zeros, not
the term, produced the 46.

Rule: never promote a term on a batch-mate-zero Average, and never put one in a
primary tier without a confirmation read. Re-run the candidate in a small
confirmation batch alongside at least two other terms with real volume, then
report the second number and say in the report which read is trustworthy and
why. This is the same relative-index mechanic as the cross-batch caveat, but it
fails in the direction that FLATTERS a term, which is the direction that puts a
weak target into a title.

The inverse also holds and is worth stating in the methodology line: the more
dead weight in a batch, the more compressed every surviving term's number is.
A run whose batch 1 is four coined terms plus one live term measures the live
term's shape (peak week, decay curve, related queries) correctly and its
magnitude incorrectly.

**The ONE zero-heavy shape with no artifact is the all-zero batch, and that is
what makes it the right way to probe coined candidates.** When every member of a
batch returns a flat zero line there is no live term for the index to normalize
against, so nothing is inflated, nothing is floored, and each zero is the term's
real state. Pack four or five coined candidates into one batch, read them, and
record them as coined with no confirmation pass. The artifact only appears when
exactly one member is live.

**Every member must be LITERALLY zero for that to hold, and a spiky
low-volume term is not a zero.** A member with even a handful of nonzero
weeks is a live term, so dropping it into a batch of true zeros makes it the
lone live member: its peak is forced to 100 and its Average is inflated to
its own peak scale. Measured: a term nonzero in only 5 of 54 weeks read Avg
81 in a batch of four literal zeros and Avg 6 in its own batch beside live
peers. The 81 was the batch-mate zeros, not demand. Probe coined candidates
with candidates only, and never park a low-volume term you actually care
about in a zero batch to save a slot; that is the one placement where its
number is meaningless in the flattering direction.

## A single dominant ANCHOR term crushes every batch-mate, and it is silent

The four-zeros rule above is one direction of the relative index; this is the
other, and it is the more dangerous one because nothing looks wrong. When one
member of a batch runs an order of magnitude above the rest, EVERY other term
in that URL is normalized against it and reads as a near-zero flat line.

Commodity, financial, and consumer mega-terms do this to technical batches. In
one run a commodity price term read the identical value in all seven batches it
appeared in while the technical terms beside it collapsed: an infrastructure
acronym that read 53 when it anchored its own batch read 2 beside it; a
photonic-material term that read 36 anchored read 3 beside it; a GPU metric
that read 39 anchored read 1. The terms were healthy. The batch was poison.

Rules:

1. Read the batch COMPOSITION before you read the numbers. If one term's
   magnitude dwarfed the rest, every other number in that batch is a floor, not
   a reading.
2. Never promote, tier, or disqualify a term on an anchor-crushed reading, and
   never record it as zero.
3. Re-run the non-anchor terms of such a batch alone or beside a comparable
   technical term before drawing any conclusion.
4. An anchor term's own number is trustworthy precisely because it is the one
   the batch normalized TO. Keep that reading; discard the rest of the batch's.

**"Beside terms that carry volume" is not the same instruction as "beside terms
of comparable volume," and the difference decides a whole tier.** A confirmation
batch that pairs four technical candidates with the run's dominant term is a
contamination of exactly the kind rule 1 describes, and it reproduces the
flattering/flooring error the confirmation was meant to remove, it just reads
like diligence instead of like a mistake. Measured: a batch of one anchor at 31
plus four technical terms returned 11, 4, 5, 2 for terms that read 41, 40, 32, 17
in their own batches; the same four re-run in a five-term batch of comparable
volume returned 20, 7, 15, 4. The first batch's four numbers were floors that,
taken at face value, would have demoted the article's entire primary tier and
promoted nothing.

Rule: size the confirmation batch like-for-like, every member of comparable
volume to the candidates being confirmed, none of them an order of magnitude
above. Run the anchor pairing as well when it is informative, because locating a
term against the run's largest term is real intelligence, but label that batch an
ANCHOR READ in the report and take the like-for-like batch as the tier figure.
When both readings exist, print both and say which one set the tier.

**A term reading roughly ten times higher in one live batch than another is a scale difference, not a contradiction, and it converts.** Two live batches that disagree on the same term have two different normalization constants, and the disagreement is arithmetic rather than noise: divide the batch's larger reading by its smaller one to get the factor, then check whether the batch's OTHER shared term converts at the same factor. Measured: a term read 4 beside a dominant security umbrella and 44 in a monitoring batch where the same bridge term read 2 against 28 elsewhere; converting the umbrella batch through that bridge put the term at 37 against 44 like-for-like, and a second term in both batches agreed within the same margin. That agreement is what makes both readings usable, and it is why an anchor batch is not automatically discardable: the anchor-crushed members convert correctly even though their raw numbers are floors. Report the range and the like-for-like figure that set the tier, and reserve the outright-discard rule for the zero-heavy shape, where the inflation is fiftyfold and every member inherits it.

**When the SAME term returns two different values that are each internally stable, decide between them by the position the term held, not by how often the value repeated.** A term reading 39 as the largest member of two batches and 11 below a larger live term in three others has self-anchored in the first pair: the batch's 100 was forced onto it, so the read beneath the bigger term is the magnitude and the batches it topped convert at 11 over 39, which is 0.282. Two checks make that a measurement rather than a guess. First, the factor must appear in BOTH statistics: 11 over 39 is 0.282 and peak 30 against peak 100 is 0.30, and agreeing ratios prove one normalization is being rescaled while disagreeing ones mean a different term or a news cycle is in play. Second, apply it to the batch's other members and require them to land in a sensible order rather than collapsing further. Repetition count is not evidence here, because a self-anchored value repeats every time that composition recurs.

**A batch whose EVERY member reads mid-double digits with a long nonzero-week history is a field of small terms, and one calibration batch converts the whole family at once.** Nothing in such a batch was ever normalized against real demand, so the numbers express only their mutual ratios scaled to whatever the top member's true volume is. Measured: four terms reading 45, 48, 38 and 33 in their own batches returned 3, 1, 1 and 1 beside a reference at 47, all from a single batch carrying the reference plus all four suspects. Build that batch before tiering anything from such a field, report the like-for-like figures as the magnitudes, and keep the own-batch numbers for internal ordering only.

**The batch carrying the dominant umbrella term is the one that gives the honest cross-term ranking, and it is worth building deliberately.** A batch anchored by the run's largest term compresses everything else to single digits, which looks like a ruined batch but is in fact the only read that ranks the mid-volume terms against the biggest one on one scale. Keep one such batch per run as a deliberate composition, take the umbrella term's own number from it, and take every other member's magnitude from a comparable-volume batch; the two together place the whole run without any arithmetic on crushed floors. Never tier the crushed members on their raw read.

## Report dual readings, and say which one carries which property

Once a term has been measured twice, report BOTH numbers and label them:

- The OWN-BATCH reading carries the term's SHAPE: peak week, decay curve,
  related queries, whether the cluster is live or decayed. Shape is unaffected
  by batch normalization, so this reading is the one to reason from.
- The reading beside a known anchor carries MAGNITUDE: where the term sits
  relative to the rest of the run. This is the reading that stops a writer from
  treating a technically-interesting term as a high-volume one.

Say explicitly in the report which reading the writer should trust for which
purpose. The failure mode this prevents is a term reading 53 in one line and 2
in another with no resolution, which the writer cannot act on at all.

**A confirmation reading confirms MAGNITUDE only, never INTENT, and the two
frequently disagree.** The confirmation read re-measures how BIG a term is; it
does not re-measure who is searching it. A term can return the identical number
in its own batch and in a live-batch confirmation and still be unusable in a
title, because the related-query block is empty on both lists. Read that pairing
as a CONFIRMED magnitude for an unattributable audience, which is the strongest
possible case for body-use only, never as an endorsement. Do not drop the
related-query read on a term just because its number survived a second
measurement, and do not let "clean confirmation" read as "safe to promote."

Two shapes this catches, both with numbers that look healthy:

- **A bare ordinary-English noun** carrying a steady 53-week baseline, an empty
  cluster on both lists, and real volume in an unrelated established field. The
  concept stays central to the article; the bare form loses the heading.
- **A phrase whose words name a real product category outside the article's
  field** (a term that reads as electronics, audio, or industrial control to
  Google while the article means an AI mechanism). Same verdict.

The replacement target in both cases is the QUALIFIED COMPOUND: the field
adjective plus the same noun ("attention value gate" against bare "value"). The
qualified form is what goes in the meta description and the body, the bare form
is named in TITLE NOTES with the empty-cluster evidence beside it, and the
report states the magnitude is real but unattributed so no writer reads the
number as encouragement.

## Compute the 53-week year-average, and use it to tell a spike from a sustained term

The extractor returns the full weekly `vals` array. Compute a SECOND number from
it alongside the nonzero-only `avg`:

```python
full53 = round(sum(vals) / len(vals), 1)   # year average across every week
```

This is the cheapest and most decisive spike detector in the run, and it is not
redundant with the peak week. `nonzero avg` averages only the weeks that carry
value, so a term with one live week and 52 zeros reads a healthy-looking number;
`full53` divides by all 53 and exposes the shape immediately. A term reading
`avg 36, full53 0.7` is a single event, not demand, no matter how respectable the
36 looks. A term reading `avg 55, full53 30.4` is sustained, with real volume in
most weeks of the year.

Rules:

- Compute `full53` for every term and read it before assigning a tier. It is what
tells you whether a peak is a baseline or a blip.
- A term with a high nonzero `avg` and a `full53` under about 2 is a one-week
  event. Put it in an H2 or body copy at most, and say in the report that the
  volume is a single week rather than sustained interest.
- A term whose `full53` is a substantial fraction of its nonzero `avg` is
  carrying a real baseline and can anchor a heading.
- Report BOTH numbers for any term you intend to promote, so the writer sees the
  spike-versus-baseline split rather than a single flattering figure.

## Report decay explicitly, the cluster curve is the strategic read

Plot the peak week and the current week for every term before writing the
recommendations, and report BOTH numbers. A term can hold a healthy
year-average while having collapsed to near zero in the latest weeks ("`LLM
security` peaked at 100 and now reads 3"); quoting only the average overstates
live demand and produces a report the writer cannot act on.

Use the same curve for the strategic call: a cluster that peaked together and
has since fallen to a low floor is the ideal setup, the volume chasers have
left, the SERP is thin, and the structural problem the article describes has not
gone away. Say that explicitly for the top few terms so the reader can see the
curve rather than take it on trust.

## Split the run into a decayed cluster and a live cluster, and name both

A single article's keyword set usually splits into two groups with opposite
reads, and the report has to carry both explicitly rather than averaging them
into one verdict:

- **The news cluster** (umbrella terms, vendor names, the event being reported)
  peaked together and has fallen to a low floor. That is the favorable setup for
the writer, but only if the report says so out loud; an average value alone
hides it.
- **The live cluster** is whatever is still holding real volume in the latest
  week. A term reading 38 in the current week against a peak of 100, with all
  rising related queries Breakout and on-topic, is the one section of the
  article with active search demand behind it. Name that section and tell the
  writer not to bury it.

Report peak week and current week for every term you intend to promote, and say
which cluster each one belongs to.

## A zero that ticks upward in the final week is a timing signal, not a dead term

A term reading 0 for 51 weeks that ticks 0, 0, 2 in the final week, when the
thing it names launched within the last few days, is on its rising edge. It is
the highest-urgency target in the run: publish into the rise, before the first
wave of trade coverage builds the SERP around it. Distinguish it in the report
from a permanent-zero coined term, which has no incumbent and no expiry
pressure and compounds quietly. The writer needs to see which targets are
clock-driven and which are not.

## A peak week that PREDATES the thing named is an inherited-meaning collision

The related-query block is not the only collision detector, and it misses the
quiet case. Read the PEAK WEEK against the launch or event date: when a phrase's
peak week falls months BEFORE the product, paper, or announcement it appears to
name, the volume is not that subject's. A phrase reading Avg 46 to 53 with peaks
in March and April, whose product shipped the following September, is carrying a
long pre-existing baseline from an earlier meaning of the same words, and the
fresh spike sits on top of it.

This is harder to catch than junk related queries because BOTH signals can be
live in one term: the same phrase can return an on-topic rising query at
Breakout (proving the new meaning is real) while its peak week sits six months
earlier (proving the old one never went away). The Average gives no way to split
the two.

Rule: check every candidate's peak week against the date of the launch, paper,
or event it names. A peak that precedes it disqualifies the BARE phrase from a
title or unqualified H2 exactly as pollution does. Mandatory qualifier form: the
vendor or owner attached in the same heading or sentence ("TypeSafe's System One
model," never "System One model"). Note in the report that the pre-launch peak
is the reason, so the writer cannot read the high number as encouragement.

## When the article's OWN core metric returns an empty related-query block

The empty-block verdict (qualified body use only, never a title target) bites
hardest when the term is the article's central metric, because the report cannot
simply drop it. Handle it by supplying the QUALIFIED FORM and assigning it a
placement, not by banning the concept:

- Give the qualified form explicitly in the primary or secondary targets
  ("AI cost per decision," not bare "cost per decision") and say why the bare
  form is unusable: empty blocks on both lists, a peak months in the past, and
  decayed latest week mean the volume is arriving from generic business and
  finance intent rather than the technical field.
- Put the qualified form in the H2 for the section it belongs to, and say in the
  report that the bare phrase may still be used in body copy.
- Offer the unattributable-volume caveat as a methodology line, so the reader
  does not read the high Average as demand for the concept.

The general shape: a high number with an empty cluster is a term Google reads as
ordinary English. Keep the concept, rename the target.

## A high Average on the news entity is a trap for the H1

In a news-pegged research run, the company or lab being reported on and the
broad category umbrella will out-score everything else while carrying a
saturated, off-intent SERP. The entity belongs in the body; the title leads with
the article's coined framework name. Add an explicit `TITLE NOTE` section to the
report naming each disqualified high-volume term with its reason, so the writer
does not revert to the biggest number.

## Breakout related queries are unclaimed coined phrases

A Breakout rising query with no established owner is functionally a coined term
the article can claim, it is where buyer intent shows up first. Report these in
the tertiary tier with the intent they signal, not just as trivia.

## The insufficient-data banner is the opportunity, not an error

"Hmm, your search doesn't have enough data to show here" and an `Average` of 0
are the same signal: zero incumbent SERP, zero competing content, full
ownership of the term once the article is indexed. Record these as
coined/insufficient-data targets with the first-mover window stated. Never skip
them for lack of volume.

## A coined AI phrase can collide with an established non-AI meaning, qualify it everywhere

Distinct from the consumer-product token collision above, and harder to catch
because the phrase sounds purpose-built. A term coined inside the article for an
AI mechanism (a "coordination tax," a "verification budget," a "fan-out
penalty") can already carry substantial volume in an unrelated established
field that uses the same words. Read the rising queries and you see the real
owner: consumer tax and retail intent ("tax filing deadline," "walmart near
me") for a phrase that reads to Google as personal finance, not AI.

This does NOT kill the term, the coined phrase is usually the article's
flagship concept and its best citation target. It kills the BARE form as a
title, H1, or unqualified H2. The rules:

- Never put the bare phrase in the title or an H1. The incumbents own that SERP.
- Every heading or sentence using it carries an AI qualifier in the SAME
  heading or sentence ("agent coordination tax," not "coordination tax"; "agent
  fan-out," not bare "fan-out").
- Name the collision explicitly in the report's TITLE NOTES section with the
  offending rising query as evidence, so the writer cannot revert to the short
  form while editing.
- Treat a mid-range Average (5-20) on such a phrase as misleading rather than
  encouraging: a meaningful share of that number is the wrong audience, and the
  Average gives no way to split it.

This is the reason to read the related-query block even for a term you have
already decided to target. A coined phrase is the one case where the author's
intent and the SERP's intent can differ completely.

END OF TRIAGE RULES
