# Commercial email verification: architecture and constraints

## The unavoidable split

Every commercial validator (ZeroBounce, NeverBounce, Emailable, Bouncer) is two things:

1. **Control plane** - API, queue, rate limiting, billing, caching, dashboard. Runs anywhere with HTTPS.
2. **Probe pool** - workers that hold the SMTP conversation with remote MX hosts. Requires IPs with 25 egress, ideally many, rotated and warmed.

A machine with no 25 egress can host (1) completely and none of (2). Say this plainly rather than implying the whole product runs there.

## Port 25 policy by provider

- **Hetzner** - blocked on new accounts, unblocked on request with a use-case explanation. Cheap and generally approves validators.
- **Vultr, OVH, Contabo** - 25 typically open; Vultr is the usual first stop.
- **DigitalOcean, AWS, GCP, Azure** - blocked by default, removal request required. AWS asks what you will send and rejects pure-probe use cases.
- The unblock request is the real gate. Write it as transactional mail for your own product; "bulk validation probes" gets denied.

## Why probe results need a confidence score

- **Accept-then-bounce.** Google and Microsoft return 250 at RCPT TO for invalid addresses and drop later. A 250 from them is policy, not existence.
- **Catch-all.** Domain returns 250 for every local part. Detect by probing a random local part and comparing.
- **Greylisting.** 450 at first contact is normal; retry after minutes, never map to invalid.
- **Catch-all detection order.** Probe a random local part, then a known-bad one, then the target; only a differing response carries signal.

## The only thing that makes results trustworthy: bounce correlation

Real existence data comes from actually sending and reading the bounce: a VERP-encoded return path per recipient, plus feedback-loop complaint handling. That means the product also operates a sending reputation, which is a different business than probing. Price and scope accordingly.

## Build order that de-risks it

1. DNS tier + API + cache + confidence scoring. Zero per-call cost, most of the value, no port 25 needed.
2. Instrument the cache to log agreement between DNS verdicts and later known outcomes.
3. One probe node on a 25-friendly provider. Measure agreement rate against known-good and known-bad addresses before selling.
4. Only then scale the pool, and publish confidence bands rather than valid/invalid booleans so inconsistent probe answers are not a support burden.

## Caching and reputation

Probe results are IP-and-time specific. Cache per (normalized address, MX) with a short TTL, and never re-probe a domain more than once per run: repeated connections from one IP get throttled or blocklisted, which silently degrades every customer's answers.
