# Vertical Selection and Sizing Evidence Base

For the task shape: "which industries should I pitch this defect to, and who would
pay to have it solved." Load when the prospect set is not yet fixed and the
question is about WHO, not about building the list.

Rule: every vertical named carries a cited reason. A category brainstorm with no
source is a failure, not a draft.

---

## 1. The report to reach for

**FBI IC3 Annual Report**, the primary government source for this class of
question. Fetch the current year's PDF, extract, grep.

```bash
curl -s -L -A "Mozilla/5.0" --max-time 60 -o ic3.pdf \
  "https://www.ic3.gov/AnnualReport/Reports/<YEAR>_IC3Report.pdf"
python -c "
from pypdf import PdfReader
t = '\n'.join((p.extract_text() or '') for p in PdfReader('ic3.pdf').pages)
open('ic3.txt','w').write(t)
"
```

What to pull out, in order of value for this task:

1. **Per-crime-type loss table.** The line that matches the defect is
   `Business Email Compromise` and `Phishing/Spoofing`. Watch the trend, not just
   the total.
2. **Non-critical-sector incident ranking.** This is the most directly useful
   artifact in the report: it ranks the industries where businesses that are NOT
   large critical-infrastructure operators report incidents, by percentage. That
   is a small-business industry ranking, which is exactly the ICP question for a
   flat-fee service. Legal services and contracting sit at the top of it, and
   that ranking is a better input than any blog list.
3. **Real estate as its own crime type.** It carries a complaint count and a loss
   figure separate from BEC, and it moves independently.
4. **Financial Fraud Kill Chain incident breakdown.** Where BEC appears alongside
   real estate as a combined category, that is direct evidence the two are the
   same crime in practice.

Reference figures from the 2025 report edition (pull the live numbers before
shipping; these illustrate shape and magnitude, not current values):

- BEC losses ~$3.05B, up from ~$2.77B the year before; ~24.7k complaints.
- Phishing/spoofing complaints ~191k and losses up roughly tenfold over two years.
- Real estate: ~12.4k complaints, ~$275M losses.
- Non-critical-sector ransomware by industry: legal services and estate planning
  ~18%, contracting services ~17%, engineering and architectural ~10%,
  consulting ~7%, non-critical manufacturing ~5%.

That last line is the finding that changes targeting. It is a government ranking
of which small-business industries report the most incidents, not an assertion.

---

## 2. The platform rules that define the bar

**Google, "Email sender guidelines" and "Email sender guidelines FAQ"**
(`support.google.com/a/answer/81126` and `/14229414`). Quote from them directly:
threshold (bulk sender = close to 5,000 messages or more per 24h to personal
Gmail accounts, counted across the primary domain including subdomains),
requirements (SPF and DKIM alignment, a DMARC record, one-click unsubscribe),
and the enforcement ramp with its date. Google states non-compliant traffic
experiences "temporary and permanent rejections."

**Microsoft, security blog threat-intelligence posts.** These carry the
*mechanism* for how misconfiguration defeats authentication, which is what makes
a pitch concrete: complex routing where the MX points to on-prem or a third-party
filter ahead of Microsoft 365 produces an authentication failure with no action
taken (reason codes appear in the post), and a DMARC record sitting at `p=none`
with action `none` delivers spoofed executive and accounting mail anyway.

**Microsoft bulk sender rules** landed on the consumer mailbox properties
(live.com, hotmail.com, outlook.com) after Google and Yahoo, and Microsoft now
factors DMARC alignment into filtering.

**Proofpoint's writeup of the enforcement timeline** is the clean summary of who
required what and when, and it states plainly why alignment is hard for anyone
using third-party or SaaS senders. Usable as trade-press corroboration, not as
the primary source.

**Cloudflare's threat report** carries a headline DMARC failure percentage across
all email, useful as scale framing. Cite it, but treat the number as vendor
research.

---

## 3. Corporate adoption, for the DISQUALIFY list

**CSC Domain Security Report** (annual, via CircleID) gives enterprise adoption
rates for DMARC, SPF, DNSSEC, CAA, registry lock, DNS redundancy, and
enterprise-class registrar across the Forbes Global 2000 and the top 100
unicorns. Use it for the negative half of the answer: enterprises are already
covered or already bought a vendor, and their remaining gap is the non-DMARC
controls, which is enterprise sales territory and not a flat-fee fix. It also
reports the share of Global 2000 companies that have implemented fewer than half
of the tracked controls, which is a real number but not a prospect for a
flat-fee service.

Trade coverage of that report quotes the adoption rates directly; the report
itself and its vendor pages 404 or redirect, so cite the trade piece and name the
originating report in the anchor text.

---

## 4. The two-failure split

One record defect, two distinct products. Get this right before ranking
verticals, because it determines which tier a vertical lands in.

| | Outbound filtered | Domain spoofable |
|---|---|---|
| Mechanism | own mail fails alignment or policy | someone else sends as the domain |
| Trigger | platform enforcement thresholds | permissive DMARC, complex routing |
| Buyer | anyone sending volume: agencies, newsletter and course operators, ecommerce, SaaS transactional mail | firms moving money or client documents over email: title and escrow, law, contracting, insurance, distribution, mortgage |
| First line of the pitch | the alignment or policy failure | the spoof exposure and the payment-redirect risk |

The 5,000-per-day threshold means a small local business is almost never the
outbound-enforcement target. Pitching them deliverability is the wrong opening.
The same firm is squarely the spoofing target, so pitch the spoof exposure and
name the payment workflow.

---

## 5. Per-industry incident evidence to cite

One trade publication per vertical, named human journalists only.

- **Real estate, title, escrow, mortgage**, trade wires covering wire fraud
  surveys and seller-impersonation growth; the national association's own member
  publication on scam targeting rates. A municipal or small-business payment
  fraud case with a quoted official is strong, citable illustration.
- **Legal**, legal-press and law-firm-client-alert pieces on BEC wire fraud, for
  the trust-account and bar-exposure angle. Bar association publications count.
- **Contracting and trades**, the payment-redirect case coverage; a real
  contractor waiting while the money went elsewhere is the whole pitch.
- **Insurance**, insurance trade press on the SME cyber gap and underinsurance,
  which shows the industry already understands and sells the risk.
- **Wholesale distribution**, trade coverage of AI-assisted invoice fraud
  targeting accounts payable, with the campaign's own numbers (volume of emails,
  share going to US recipients, the ACH amount requested) taken from the vendor's
  threat-intelligence post rather than the trade piece.
- **Freight**, trade press on double brokering and cargo fraud as an
  identity-and-email crime.

Vendor threat-intelligence posts and trade articles about them are two different
sources; quote the vendor for the campaign numbers and the trade piece for the
industry impact.

---

## 6. Sizing for a flat-fee offer

Price the fix against one repeated loss, not against hours. Name the single
recurring event the buyer already feels (an invoice that got no reply, a quote
never chased, a closing wire re-routed) and state that it repeats for as long as
they own the domain while the fix happens once. That comparison is the pitch; a
labor-hour justification is not.

State what the offer does NOT cover, in the same deliverable: no inbox placement
guarantee (a mailbox provider decides that), no bulk sending setup, no legal or
compliance conclusion. This is the credibility half of the positioning and it
belongs in any recommendation of who to sell to.
