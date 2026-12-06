---
name: email-validation
description: Use when validating email addresses or port 25 access.
trigger: "user asks about email validation, verifying an address without sending, MX records, port 25 access, SMTP probing, deliverability, or building an email verification API"
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [email, deliverability, smtp, dns, validation]
    related_skills: [email-sender, himalaya]
---

# Email Validation and SMTP Reachability

## When to use
- "Do we have access to port 25 / can this machine send or probe mail?"
- "Validate this list of emails without sending anything."
- Designing or pricing an email verification service.

## Answer capability questions by measuring, in both directions

A question about access to a port is answered with a probe, not with an assumption from config or docs. Cover both directions and report per-port results, because "port 25" means two different things to the asker:

1. **Inbound.** Is anything listening, and can a process bind it?
   `ss -ltnp | grep -w ':25'` and a `socket.bind(('0.0.0.0', 25))` attempt. Ports below 1024 need root, so a non-root bind returns `Permission denied` regardless of network policy.
2. **Outbound.** Per-port connect with a banner read, against real hosts. Use `scripts/mx_lookup.py --probe <domain>` or a plain socket loop. A timeout on 25 with an instant banner on 587 is the signature of a port-specific egress block, not a DNS or general network problem.

Then answer the use case, not the port. Vinny asks capability questions to plan work, so an answer narrowed to the use case you assumed gets a correction ("I don't want to send mail with it"). Enumerate what the machine can and cannot do for that class of work: DNS-level validation, API-based validation, SMTP-level probing, receiving mail.

**A capability question is answered, not acted on.** He asks these to scope his own plans, so the deliverable is the measured answer and nothing else: no scaffolding offered, no code written, no reading his project directories to "see what exists", and no memory writes capturing his preferences. Those are all order-required actions. Offering "want me to build the DNS tier?" on a question about port availability reads as ignoring what he asked.

**Say what this host does, never what his does.** All measured claims are scoped to the machine the probe ran on. Never extrapolate the result to the asker's own laptop or ISP.

**Resolve IPv4 explicitly before concluding a port is blocked.** `getent hosts` and `getaddrinfo` without `AF_INET` can return an AAAA record for a mail host and then fail on every port, which reads as "everything blocked" when the IPv4 path is wide open. Always `socket.getaddrinfo(host, port, socket.AF_INET, socket.SOCK_STREAM)` and print the resolved IP with the result so the report is auditable.

## The probe path: what to do in order

1. **DNS tier first, always.** Syntax, MX lookup, null MX (RFC 7505, an explicit "this domain accepts no mail"), disposable-domain list, role accounts, typo suggestions. DNS over UDP/53 and HTTPS work on machines where 25 is fully blocked, so this tier is never blocked and carries most of the real signal.
2. **SMTP tier only where 25 egress exists.** Connect to the MX, `EHLO`, `MAIL FROM:<>`, `RCPT TO:<addr>`, read the code, `QUIT` before `DATA`. Never send `DATA` on a validation probe.
3. **Report a confidence, not a boolean.** A single probe is one observation from one IP at one moment.

Use `scripts/mx_lookup.py` for MX resolution and port probing. It is pure stdlib (a minimal DNS packet parser plus socket probes) because `dig` and `dnspython` are frequently absent; do not burn calls looking for them first.

## Pitfalls

- **A port-25 question is not a port-25 problem.** Someone asking about 25 egress is often already probing successfully from their own connection, so a confident "your ISP blocks it, you need a VPS" is a false correction even though residential blocks are common. Egress policy varies by ISP, plan, and account, and a host already running RCPT TO probes needs no migration advice. Report the measured host, ask nothing, assert nothing about theirs.
- **Alternate ports are not a side door.** MX hosts do not offer unauthenticated SMTP submission on 587/465/2525. Verified against Google, 1and1/IONOS, and Proofpoint MX: timeouts on 25, `ConnectionRefused` on 587/465. If 25 is blocked, SMTP-level validation is unavailable from that host, full stop.
- **A 250 at RCPT TO proves nothing at the large providers.** Google and Microsoft accept-then-bounce, returning 250 for valid, invalid, and catch-all alike, so the probe measures policy rather than existence. A 550 is informative; a 250 from them is not.
- **Catch-all domains return 250 for everything.** Detect them by probing a random local part on the same domain before trusting any 250.
- **Greylisting returns 450/451.** It means try later, not invalid. Never map a 4xx to "bad address".
- **Probing costs sender reputation.** Each connection from an IP is logged; repeated probing of the same MX from one IP gets it throttled or blocklisted. Rotate and cache.
- **The instabox sandbox has no port 25 in either direction** (no listener, non-root cannot bind, all outbound 25 attempts time out to Google, Microsoft, Yahoo, IONOS and Proofpoint MX, while 587/465 connect with banners). Re-test with the script rather than assuming, since the machine can change, but do not promise SMTP validation from this host.

## Building a verification product

See `references/commercial-validation-architecture.md` for the control-plane versus probe-node split, which hosting providers unblock port 25, and why bounce correlation is the only thing that makes results trustworthy.
