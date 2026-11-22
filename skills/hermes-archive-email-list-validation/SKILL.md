---
name: email-list-validation
description: Use when validating email lists or checking port 25.
---

# Email List Validation

Class of task: cleaning/validating email address lists, confirming mailbox existence, and diagnosing port 25 connectivity for verification work.

## Standing Rules

- Never override a user's stated environment constraint ("port 25 is blocked on server X") by testing from a DIFFERENT machine and declaring it false, the constraint applies to a specific execution context, and a probe from elsewhere proves nothing about that context. Ask where the constraint applies (which server/sandbox/agent) before concluding anything.
- When the user asks to "research" a problem, deliver authority-source-backed findings (provider documentation, official APIs), not just local live tests. A local test shows what happened on one machine; it does not answer the user's question about a different environment.
- Be honest about the ceiling: SMTP RCPT TO confirmation is the strongest validation that exists. Catch-all domains and hardened hosts are unverifiable by ANY tool; mark them unknown, never clean.

## Procedure (in order)

1. Syntax filter: RFC 5322 format check. Free, instant.
2. DNS/MX check: resolve MX records per domain (port 53, works anywhere). No MX = definite dead address, remove. This stage needs no port 25 and runs from any machine.
3. SMTP RCPT TO probe (port 25): the only stage that confirms a specific mailbox. Connect to the MX host on port 25, EHLO with a real domain the user owns, STARTTLS, re-EHLO, MAIL FROM a real mailbox, RCPT TO the candidate, read the reply, QUIT before DATA. Classify: 250 = exists, 550/551/553 = dead, 4xx/252 = retry or unknown, timeout = greylisted, try next MX then unknown.
4. Catch-all detection: probe one guaranteed-nonsense address per domain FIRST. If the server returns 250 for it, the domain is catch-all and a 250 on the real address proves nothing. Mark catch-all domains unknown.
5. Fallback for port-25-blocked environments: run the probe from a VPS with port 25 egress (Contabo open by default; Hetzner/Vultr/AWS on request; DigitalOcean/Google Cloud publish no reliable route), or use a verification API (Kickbox, ZeroBounce, NeverBounce, Emailable, all under 1 cent/address, endpoints verified Oct 2026), which runs the same probe from warmed IPs. No port 25 is needed on the calling side for the API route.

## Pitfalls

- Do not use smtplib for STARTTLS probing on this Windows Python build, its starttls raises ValueError (server_hostname) before the conversation happens. Use raw sockets: socket.create_connection, read the banner, EHLO, STARTTLS with ssl._create_unverified_context(), re-EHLO. This works first try.
- A plaintext probe that times out is NOT proof of a port block, receivers greylist first-time plaintext connections from unknown senders and the silent timeout looks identical to a blocked port. A 220 banner is proof of an open port; a timeout is only proof of silence.
- Ports 587/465 are submission ports (authenticated relay) and never substitute for verification probing, receiving servers do not answer RCPT TO probes there. The verification conversation is port 25 only. The user's sending can work fine through a relay on 587 while every direct probe dies on 25; both facts are true simultaneously.
- Pace probes 2+ seconds apart per receiving domain, rapid sequential RCPT TO looks like a dictionary attack and gets the IP throttled or blocked.
- Always run a canary first: connect to gmail-smtp-in.l.google.com:25 and require a 220 banner. If it hangs from the environment you are executing in, that environment blocks port 25 and every probe would return a silent timeout that looks like data. Do not run the verification from there.
- Sandbox/WSL/container network paths are not the host's network path, test the canary from inside the sandbox before trusting results from it.

## Environment Notes

- dnspython is installed on the Python 3.11 interpreter (C:\Users\<user>\AppData\Local\Programs\Python\Python311\python.exe), NOT on the default python 3.14 on PATH. Use 3.11 for validation work.

## Ready-made Script

scripts/validate_emails.py, tested end-to-end (live 550 classifications against Gmail and Microsoft). Implements all stages above with pacing, MX retry, and catch-all detection. Run: "C:\Users\<user>\AppData\Local\Programs\Python\Python311\python.exe" validate_emails.py list.txt, writes good.txt, bad.txt, unknown.txt.
