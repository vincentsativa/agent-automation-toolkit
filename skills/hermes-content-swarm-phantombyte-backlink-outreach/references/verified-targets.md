# Verified Backlink Outreach Targets

Contact paths verified by scrapling fetch of each live page. Re-verify before reuse: emails move, programs close, sites 404. Paths in this file have gone stale before, so treat every URL here as a candidate to probe, not a fact.

## Syndication platforms (free accounts)
- **HackerNoon** (hackernoon.com/contribute, 200), no public email on the page; contribute flow is the entry point. Active ai-agents tag with hundreds of posts. In-body and author-bio links reported dofollow but NOT independently confirmed; verify the live rel on a rendered article before counting it.
- **DZone** (dzone.com), real paths are `/pages/contribute` (200, emails [REDACTED_EMAIL] and [REDACTED_EMAIL]) and `/writers-zone` (200). The submit guide lives at `/articles/how-to-submit-a-post-to-dzone` (200; the older `/articles/how-to-post-to-dzone` is a 404). Editorial review, 2M+ devs.
- **freeCodeCamp News** (freecodecamp.org/news), contributor entry point is `https://contribute.freecodecamp.org/#/`, linked from `/news/about/`. Contact [REDACTED_EMAIL] ([REDACTED_EMAIL] is for donations). The older `/news/how-to-write-for-freecodecamp-news` path is a 404. Long-form technical tutorials fit the Build It Yourself catalog.
- **Hashnode** (hashnode.com, 200), dev blogging, canonical support. Contact [REDACTED_EMAIL]. Dofollow claim unconfirmed; verify the live rel.
- **dev.to** (dev.to), cross-post with `canonical_url` front matter pointing to the original; 4M+ community; heavily cited by AI engines.

## Technical publications with editorial staff (contributor programs verified live)
- **InfoQ** (infoq.com/write-for-infoq/, 200), [REDACTED_EMAIL] for pitches (sales@, marketing@, feedback@ also appear on the page; use editors@). Strong enterprise and AI coverage.
- **Smashing Magazine** (smashingmagazine.com/write-for-us/, 200), front-end and web dev, high authority. No email exposed on the page; use the form.
- **The New Stack** (thenewstack.io/contributions/, 200), `/contribute/` is a 404; the live path is `/contributions/`. [REDACTED_EMAIL].

## Newsletters (pitch by email)
- **TLDR AI** (tldr.tech/ai), 1.1M subscribers, engineering-focused daily. No public submission form exists (verified: /submit, /pitch, /pitch-us all 404). Contact: [REDACTED_EMAIL] (from their privacy page).
- **Latent Space** (latent.space), 200k+ subs, top 10 US tech podcast. Contact: [REDACTED_EMAIL] for pitches, [REDACTED_EMAIL] for sponsorships only. Verify against the live `/about` page: the older `/p/write-for-us` path is a 404, so do not cite it.
- **Interconnects** (interconnects.ai), Nathan Lambert. Contact: [REDACTED_EMAIL].
- **The Rundown AI** (therundown.ai), Contact: [REDACTED_EMAIL].
- **Last Week in AI** (lastweekin.ai), Substack; no public email found; pitch via reply-to-issue. Weekly roundup format: wants single link-worthy items.
- **Ahead of AI** (aheadofai.com), Sebastian Raschka, 200k+ readers; pitch only technically deep pieces.
- **Alpha Signal** (alphasignal.ai), no public email on site; contact via about/advertise paths.
- **Ben's Bites** (bensbites.com), Substack; pitch via work-with-us page or reply.

## Communities and aggregators
- **Hacker News**, submit max 1/week, self under real name, engage comments; links are redirects but downstream citations are the real value.
- **Lobsters** (lobste.rs/about, 200), high technical bar, zero self-promo tolerance; cultivate, comment first, submit others' work sometimes.
- **daily.dev** (daily.dev, 200), dev discovery feed, millions of users. Submitter contact [REDACTED_EMAIL].
- **Product Hunt** (producthunt.com, 200), launch surface rather than a link surface. [REDACTED_EMAIL].

## Relationship targets
- Tool maintainers documented in PhantomByte tutorials (Scrapling, Hermes/Nous Research, Rotunda, MoneyPrinterTurbo), send the tutorial link, no ask; maintainers add tutorial links to READMEs (contextual dofollow). This is the highest-signal, lowest-risk source available because it is on-topic and not link-scheme shaped.
- Connectively (ex-HARO), Featured, Qwoted, expert quote requests; respond only where genuine first-hand experience exists.

## Verification technique notes
- Emails often hide from rendered text but appear in raw HTML: grep `page.html_content` with an email regex.
- Check /about and /privacy when the homepage shows no contact (TLDR's contact lives in /privacy, Latent Space's pitch address on /about).
- Guessed /submit paths that 404 mean the path does not exist; find the real one or mark the contact honestly.
- `[email protected]` obfuscation means the address is in the href or raw body; grep it.
- Some homepages return a noisy email match set containing build artifacts rather than real contacts (a Quora fetch returned a webpack chunk name as an "email"). Sanity-check every hit against a plausible domain before it enters a report.
