---
name: phantombyte-offer-pages
description: Use when building an offer page on phantom-byte.com.
---

# PhantomByte Offer Pages

A one-page offer on phantom-byte.com: a free check or free findings first, a flat-priced fix by email, an optional monthly monitoring plan. The reference page is `https://phantom-byte.com/email-deliverability-rescue`. Also read this when a plan needs that page's form, its storage or its style.

## Source and style

- Page source: one HTML file per offer in `C:\Users\<user>\workspace\phantom-byte-website\`. The same folder holds `SITE-REFERENCE.md` with the deploy and endpoint map.
- Measure the reference page's live computed styles before writing a new one; do not work from memory of how it looks. Tokens measured on the reference page:
  - Page background `rgb(250, 246, 239)`; card background `rgb(255, 253, 249)`, border `rgb(233, 223, 210)`, radius 18px.
  - Main text `rgb(44, 37, 33)`; intro text `rgb(74, 64, 56)`; muted text `rgb(111, 101, 92)`.
  - Accent purple `rgb(123, 44, 191)` for the site name link and outlined buttons; button purple `rgb(157, 78, 221)` with white text, radius 14px; dark pill `rgb(44, 37, 33)` with text `rgb(255, 253, 249)`, radius 50px.
  - Headings Georgia serif (H1 50px bold, H2 28px bold, H3 20px bold); body system sans-serif 16px, intro 19px.
  - Voice: first person, short sentences, a question as the H1.
- Section order of the reference page: top bar with anchor links and a dark pill button; H1 question, intro, a muted note on what the visitor sees, the free tool or request form; a comparison table; "three questions only you can answer"; the report or proof; "pick your path" as three bordered cards; "what the price buys you"; what the check can and cannot tell you; what is not promised; who it is for; monitoring; "start here, it costs nothing" with the free button above the paid button; guides subscribe; footer.
- The free button stays above the paid button. Prices, headings and button labels that name the price come from one config value, never typed twice.
- A newer offer page may live with its build in its own skill folder (`.pi/agent/skills/<offer>/website/`: `build.py`, `template.html`, the built page), not in `workspace/phantom-byte-website`. Check both before concluding a page has no source.

## Paid button and the PayPal link

- The paid CTA points at a PayPal payment link of the form `https://www.paypal.com/ncp/payment/<code>`. The code is a server-side record created inside the PayPal business account at `https://www.paypal.com/ncp/links/create` (product name, price, description, then copy the link). The amount cannot be appended to, or edited in, an existing link: a different price is a different link, created in that flow while signed in.
- The page ships with the paid button inert: `class="cta alt is-off"`, `aria-disabled="true"`, `title="Payment link not set yet"`, and `href="#start"`. When the link exists, replace the href with it and drop the `is-off` class, `aria-disabled` and the title in the same edit.
- Never assume the site's contact address (`hello@phantom-byte.com`) or a `paypalme`/username guess is the PayPal account. Probe instead: `https://www.paypal.com/donate/?business=<addr>&amount=495` renders a donation page for a live business account and returns "This organization's account is inactive" for one that is not. Same for a PayPal.Me handle: `https://www.paypal.com/paypalme/<handle>/495` resolves or returns "We can't find this profile".
- Signing in: the vault's masked login prompt cannot be delivered from a Telegram session, so the sign-in has to come from a browser that is already signed in. Read that browser's tab list (`Target.getTargets`) before asking for anything. PayPal refuses the automation browser itself at `paypal.com/signin` with "You have been blocked. We couldn't load the security challenge", and a new session on that browser is blocked the same way, so do not spend calls retrying there. The route that works is his own Chrome window, already signed in, driven through `computer_use` by `pid` and `window_id`, procedure in `references/driving-signed-in-chrome.md`.
- Ask for his hands on one line only when no signed-in window exists: `hermes vault add https://www.paypal.com`.
- Creating the link is the paid step; verifying it is opening the returned `ncp/payment` URL and reading the item name and total off the checkout page. Until that read shows the right title and price, the button stays inert.

## Form and storage

- The form posts JSON to `https://phantom-byte-contact-ionos-1091380733401.us-central1.run.app/api/contact-form` with `name`, `email`, `domain`, `message`, `source`.
- Handler source on this machine: `C:\Users\<user>\workspace\capture-deploy\capture-server.js`. It refuses a submission with an empty `name`, `email` or `message` (status 400), so a field the page calls optional must still be sent non-empty.
- Each submission is saved to the Firestore collection `contact_submissions` (project `gen-lang-client-0237860564`) and a notice goes to `hello@phantom-byte.com` over SendGrid with the subject prefix `New Contact Form:` and Name, Email and Message lines in the body.
- The handler stores a fixed `source`; the page's own `source` survives only inside `raw_data`. Make a new page's requests identifiable by the first words of `message`, or change the handler to store the sent `source`.
- The running service can differ from the local source file. Confirm on the running service before the page promises a behaviour such as a confirmation link.

## Reading requests back

- A direct Firestore read needs Google application default credentials. Check for them first (the gcloud `application_default_credentials.json` and the `GOOGLE_APPLICATION_CREDENTIALS` variable).
- When they are absent, read the notice emails from the inbox over IMAP with the login the email-sender skill uses, and keep a processed-request list keyed on email, message and submitted time so nothing is handled twice.
