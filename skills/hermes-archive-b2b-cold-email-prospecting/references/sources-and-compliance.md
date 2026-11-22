# Source Legitimacy, Defect Screening, and Outreach Compliance

Depth for defect-qualified prospecting runs. Always-on rules live in
SKILL.md; this file is the decision detail.

## 1. Source legitimacy table

Check a source's terms BEFORE building a collection step on it. If the terms
forbid automated extraction or outreach use, the source is out, even when the
data is visible in a browser.

| Source | Verdict | Mechanism |
|---|---|---|
| OpenStreetMap via Overpass | ALLOWED | ODbL 1.0 permits commercial use with attribution; nothing restricts contacting a listed business |
| State business registries / open data portals (e.g. Socrata JSON APIs) | ALLOWED | Public government records; business names and addresses are facts. Read the portal's terms text before bulk pulls |
| A company's own published contact page | ALLOWED | The business published the address to be contacted; a site whose own terms say no unsolicited commercial email is skipped individually |
| Chamber / association / exhibitor directories | ALLOWED, manual only | Published to be read, but terms vary per organization; quick terms check per site, no automation |
| Paid prospecting vendors (Hunter etc.) | ALLOWED | The product's designed use; still verify every address and run the same screen as free-sourced rows |
| Google Places API | Permitted route, fallback only | Maps Platform terms limit storing/exporting place attributes; duplicates what OSM gives free. Read the live terms before use |
| LinkedIn | DISQUALIFIED as a source | User agreement bans scrapers/crawlers/scripts and renting data; manual network viewing cannot be a pipeline |
| OpenCorporates | DISQUALIFIED as a volume source | Free web access is personal use only; automated and bulk extraction prohibited without paid API. State registry portals carry the same records free |
| WHOIS/RDAP as a contact source | DISQUALIFIED | gTLD registrant data is redacted by default; RDAP yields registrar/abuse contacts, not sales contacts |
| Purchased lists, unscreened | DISQUALIFIED by rule | Addresses with no per-address provenance carry the CAN-SPAM aggravated-violation exposure (harvesting/dictionary-attack clause) |

## 2. Mail-record defect screening rule

Precondition: the domain must have at least one MX record. No MX means no
deliverability problem to sell and no reply path; never a prospect regardless
of other findings.

A domain QUALIFIES with MX present plus any one of:
- D1 no SPF record
- D2 SPF all mechanism is +all or ?all
- D3 SPF ends in ~all
- D4 SPF exceeds the 10 DNS-lookup limit (true count, includes followed)
- D5 no DMARC record
- D6 DMARC policy p=none (including a missing p= tag)
- D7 DKIM revoked (a selector publishes an empty p= value)
- D8 DKIM unverifiable (a wildcard TXT answers every _domainkey probe)

Not qualifying on their own: no DKIM on common selectors (routine false
negative from custom selector names; only upgrades copy for an already
qualified domain), missing MX, DMARC p=quarantine (enforcement working, not a
defect).

Carry the defect code per row so the first line of the cold email names the
exact finding.

## 3. B2B cold outreach compliance limits (CAN-SPAM)

The FTC compliance guide (ftc.gov/business-guidance/resources/can-spam-act-compliance-guide-business)
states the concrete limits; 15 USC 7704 carries the statute text:
- From/To/Reply-To and routing must identify the actual sender; no aliasing.
- Subject line must not be deceptive; stating the actual finding qualifies.
- Message must disclose it is an ad.
- Every message must carry a valid physical postal address (street, USPS PO
  box, or registered private mailbox).
- Opt-out mechanism must work for at least 30 days after send; opt-outs
  honored within 10 business days (same-day is the house standard).
- Each separate violating email is subject to penalties up to the FTC's
  current inflation-adjusted maximum (five figures; check the FTC page for
  the current figure, it adjusts over time).
- Addresses obtained by harvesting or dictionary attacks are an AGGRAVATED
  violation (15 USC 7704(b)(1)(A)); this is why contact collection stays
  confined to the company's own published pages and terms-compliant
  directories.
- CAN-SPAM preempts state email laws except falsification/fraud; spot-check
  any new state before expanding a run beyond the current one.

Before any first send, read the send script's actual template for a postal
address and an ad identification line; both are commonly missing from
hand-rolled outreach scripts and both are per-message violations.

## 4. Vetting GitHub tooling before recommending it

Never cite a repo from memory; pull live metadata before it enters a plan:

```
curl -s "https://api.github.com/search/repositories?q=<terms>&sort=stars&per_page=5"
curl -s "https://api.github.com/repos/<owner>/<repo>"   # stars, pushed_at, license, archived
```

Rules for what the metadata means:
- No license file at all = unusable, regardless of quality; skip it.
- Archived = dead; a dead repo costs more than building the small piece.
- Thin (low stars, long-ago push, redundant with existing tooling) = skip; only
  adopt what closes a gap the current tooling actually has.
- Prefer maintained, permissively licensed (MIT/Apache/BSD/Unlicense) tools
  that close a real gap over adopting any wholesale replacement.

For SPF/DKIM/DMARC checking specifically, checkdmarc
(github.com/domainaware/checkdmarc, Apache-2.0, pip installable, single
maintainer) is the one repo worth importing: it follows include chains and
counts lookups per mechanism including void lookups. pyspf
(github.com/sdgathman/pyspf) is the reference SPF implementation and the
second choice. The many single-purpose "DMARC checker" repos are thin,
redundant, or unlicensed; skip them.
