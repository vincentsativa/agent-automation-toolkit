---
name: swap-ads
description: Swaps ad/CTA creatives across all article pages, index.html, and the process-article template on articles.phantom-byte.com. Use when changing ad copy, replacing affiliate offers with owned CTAs, or updating the site-wide promotional slot. Triggers on phrases like "change the ad copy", "swap the ads", "update the CTA", "replace ads", "new ad creative", "change the affiliate offer", or "update the site-wide promo".
---

# Swap Ads Skill

## CANONICAL CREATIVES (source of truth)

Two different creatives live on every article. Do not confuse them, do not regenerate their markup, do not retype them from memory.

| Slot | Creative |
|------|----------|
| `ad-slot-article-top` and `ad-slot-horizontal` (index) | Sovereign AI Stack, "⚠️ Exit the Cloud" / **The part the article left out.** / `Send me the blueprint` / `https://sovereign-ai-stack.phantom-byte.com?utm_source=article&utm_medium=card&utm_campaign=sovereign-stack` |
| `ad-slot-article-bottom` | agent-automation-toolkit repo, "⚡ Open Source · MIT · Free" / **My Agent Wrote This. I Edited It.** / `Clone The Repo Free` / `https://github.com/vincentsativa/agent-automation-toolkit` |

The reference page for the top creative is `https://articles.phantom-byte.com/agent-idea-basin-fork-and-flush.html`. Before any swap, curl that page, cut the `ad-slot-article-top` block out of the served HTML, and use it byte for byte. That page and `748b-deepseek-v4-1-flash-one-rtx-4090-vram-not-the-wall.html` are the two files to diff against when something looks wrong.

Hard rules learned on 2026-12-05:

- Copy, never type. Retyping a creative from a skill file or from memory is how 24 pages ended up on a retired headline and 267 correct buttons were rewritten.
- Edit text inside the existing block. Leave its classes, inline styles and indentation alone; the site carries at least four markup variants and a rebuilt block drops the styling on 13 of them.
- Top and bottom are different offers. Writing the same copy into both slots is wrong by definition.
- The article body is off limits. These scripts touch CTA blocks only; if a section looks moved, compare against the backup taken before the run, not against the last deploy.
- No em dashes in copy. Banned site-wide.

## Overview

Swaps the CTA/ad creative across:
- All article HTML pages (top + bottom slots in each)
- `index.html` (horizontal ad slot)
- `process-article` skill template (so future articles get the new creative)

Uses the `scripts/swap-ads-v2.py` script and regex-based replacement.

## WORKFLOW

### Step 1: Get the creative from the live page, not from this file

Fetch the reference page, extract its `ad-slot-article-top` block, and treat that HTML as the creative. If a NEW creative is being introduced, get from the user: label, headline, body, button text, link URL, and whether it is an owned/free resource. Then write it into one reference page first, verify it on that article, and only then roll it out.

- Owned/free resource (this site's own offers, the toolkit repo) → no disclaimer, no `rel="nofollow sponsored"`, no "Partner Offer".
- Affiliate offer → keep `rel="nofollow sponsored"` and a "Partner Offer" label.

### Step 2: Never rebuild the block, edit inside it

Edit `C:/Users/<user>/workspace/articles/scripts/swap-ads-v2.py`:

Update the three `NEW_AD_*` constants at the top of the script:
- `NEW_AD_TOP`, for article top slot (`ad-slot-article-top`)
- `NEW_AD_BOTTOM`, for article bottom slot (`ad-slot-article-bottom`)
- `NEW_AD_INDEX`, for homepage horizontal slot (`ad-slot-horizontal`)

Each uses this template (update the `{PLACEHOLDERS}`):

```html
<div class="ad-slot {AD_CLASS}">
    <a href="{LINK_URL}" target="_blank">
        <div class="ad-creative" style="background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%); padding: 24px; border-radius: 12px; box-shadow: 0 4px 15px rgba(0, 255, 136, 0.25); border: none; {EXTRA_STYLES}">
            <p style="font-size: 0.7rem; color: {LABEL_COLOR}; margin-bottom: 12px; text-transform: uppercase; letter-spacing: 1px; font-weight: 700;">{LABEL}</p>
            <h4 style="margin: 0 0 12px 0; color: #ffffff; font-size: 1.3rem; font-weight: 700; text-shadow: 0 2px 4px rgba(0,0,0,0.4);">{HEADLINE}</h4>
            <p style="margin: 0 0 16px 0; font-size: 0.95rem; line-height: 1.5; color: #e0e0e0; font-weight: 400;">{BODY}</p>
            <div style="text-align: center;">
                <span style="display: inline-block; padding: 11px 22px; background: linear-gradient(90deg, #00FF88 0%, #00cc6a 100%); color: #0a0a1a; border-radius: 6px; text-decoration: none; font-weight: 700; font-size: 0.95rem; box-shadow: 0 3px 10px rgba(0, 255, 136, 0.35);">{BUTTON_TEXT}</span>
            </div>
        </div>
    </a>
</div>
```

**For owned/free resources (no disclaimers):**
- Remove the wrapper `<div>` with `ad-performcb`, `data-campaign-id`, `data-subid`
- Remove `rel="nofollow sponsored"` from the `<a>` tag
- Label should be something direct (not "Partner Offer" or "Sponsored")

**For affiliate offers (keep tracking):**
- Keep `rel="nofollow sponsored"` on the `<a>` tag
- Label should include disclosure like "Partner Offer" or "Sponsored"

### Step 3: Test Locally on One File (MANDATORY)

```bash
cd C:/Users/<user>/workspace/articles

# Walk each ad slot with a div-depth counter and compare it to the reference block
python - <<'EOF'
import glob
for f in glob.glob("*.html"):
    s = open(f, encoding="utf-8").read()
    i = s.find('<div class="ad-slot ad-slot-article-top">')
    if i == -1: continue
    blk = s[i:s.find('</a>', i)]
    if not ("The part the article left out." in blk and "Send me the blueprint" in blk and "utm_source=article" in blk):
        print("MISMATCH", f)
EOF
```

Expect no output. Anything printed is a page that will serve the wrong copy.

### Step 4: Run on All Files (After Approval)

```bash
cd C:/Users/<user>/workspace/articles

python scripts/swap-ads-v2.py
```

Expected: every page that carries the slot. Count them first (`grep -l 'ad-slot-article-top' *.html | wc -l`) and expect the same number to change.

### Step 5: Verify the article layout did not move

The body must stay in this order, matching the reference page: last section → email signup → coffee CTA → tutorials/DEV CTA → share footer → `</div>` closing `.article-body` → bottom CTA slot.

```bash
cd C:/Users/<user>/workspace/articles

python - <<'EOF'
import glob, re
def end(s, start):
    d = 0
    for m in re.finditer(r"<div\b|</div>", s[start:]):
        d += 1 if m.group(0).startswith("<div") else -1
        if d == 0: return start + m.end()
for f in sorted(glob.glob("*.html")):
    s = open(f, encoding="utf-8").read()
    b = s.find('<div class="article-body">')
    if b == -1: continue
    be = end(s, b)
    ft = s.find('class="article-footer"')
    if not (b < ft < be): continue
    tail = s[end(s, s.rfind("<div", 0, ft)):be]
    if re.search(r"<h2|<p[ >]", tail):
        print("ARTICLE TEXT AFTER FOOTER", f)
EOF
```

Expect no output. A hit means a section was appended past the share buttons and renders outside the reading column; that is what happened to `748b-deepseek-v4-1-flash-one-rtx-4090-vram-not-the-wall.html`, and the fix is to move that block back to just before `<div class="article-email-signup">`.

### Step 6: Update the process-article skill template

`C:/Users/<user>/.pi/agent/skills/process-article/SKILL.md` must carry the same two creatives and the same tail order, so new articles are born correct. Copy the blocks from the reference page rather than editing them from memory, and keep the two slots different.

### Step 7: Run SEO Maintenance

```bash
cd C:/Users/<user>/workspace/articles

python seo-maintenance.py --all
```

This regenerates:
- `sitemap.xml` (72+ URLs)
- `rss.xml` (50 articles)
- `llms.txt` (for AI crawlers)

### Step 8: Git Commit

```bash
cd C:/Users/<user>/workspace

git add articles/*.html articles/index.html articles/sitemap.xml articles/rss.xml articles/llms.txt articles/scripts/swap-ads-v2.py
git commit -m "feat: swap ads to <new-ad-description> + SEO maintenance"
```

### Step 9: Build & Deploy to Cloud Run

```bash
cd C:/Users/<user>/workspace/articles

gcloud builds submit --config cloudbuild.yaml --timeout=300s
```

Wait for build + deploy to complete (typically 1-3 minutes).

### Step 10: Verify Live

```bash
sleep 15

# Check homepage loads
curl -sI "https://articles.phantom-byte.com/" | head -1

# Check article loads
curl -sI "https://articles.phantom-byte.com/why-your-ai-agent-went-paralyzed.html" | head -1

# Check HSTS headers
curl -sI "https://articles.phantom-byte.com/" | grep -i "strict-transport"

# Check new copy is served (top slot)
curl -s "https://articles.phantom-byte.com/" | grep -c "The part the article left out."

# Verify the old creative is gone
curl -s "https://articles.phantom-byte.com/748b-deepseek-v4-1-flash-one-rtx-4090-vram-not-the-wall.html" | grep -c "Own Your Weights"  # should be 0

# Verify sitemap/RSS
curl -s https://articles.phantom-byte.com/sitemap.xml | grep -c '<loc>'  # 72+
curl -s https://articles.phantom-byte.com/rss.xml | grep -c '<item>'     # 50
```

Expected:
- `200 OK` for homepage and articles
- `strict-transport-security` header present
- New ad text present, old ad text absent
- 72+ sitemap URLs, 50 RSS articles

### Step 11: Submit to Google

```bash
cd C:/Users/<user>/workspace/articles

python seo-maintenance.py --submit-url="https://articles.phantom-byte.com/sitemap.xml"
```

### Step 12: Report Success

```
✅ ADS SWAPPED & DEPLOYED

**New creative:** <label> → <headline>
**Link:** <url>
**Updated:** 78 articles + index.html + process-article template
**SEO:** sitemap (72 URLs), RSS (50), llms.txt regenerated
**Google:** Submitted via Indexing API

**Backup:** articles/backup-sovereign-ad-swap-YYYY-MM-DD/
```

## FILE PATHS

| Path | Purpose |
|------|---------|
| `C:/Users/<user>/workspace/articles/scripts/swap-ads-v2.py` | The ad swap script (edit NEW_AD_* constants) |
| `C:/Users/<user>/workspace/articles/` | All article HTML files |
| `C:/Users/<user>/workspace/articles/index.html` | Homepage with horizontal ad slot |
| `C:/Users/<user>/.pi/agent/skills/process-article/SKILL.md` | Template for new article generation |
| `C:/Users/<user>/workspace/articles/748b-deepseek-v4-1-flash-one-rtx-4090-vram-not-the-wall.html` | Reference article to diff against |
| `https://articles.phantom-byte.com/agent-idea-basin-fork-and-flush.html` | Live page carrying the canonical top creative |
| `C:/Users/<user>/workspace/articles/seo-maintenance.py` | SEO auto-generator (run on every deploy) |
| `C:/Users/<user>/workspace/articles/cloudbuild.yaml` | Cloud Build config for deployment |

## AD SLOT LOCATIONS IN HTML

All article pages have two ad slots:
1. **Top**, after `</figure>` (featured image), before `<!-- Article Body -->`
2. **Bottom**, after `</div>` (article-footer), before `</article>`

Homepage has one ad slot:
1. **Horizontal**, inside `<section class="ad-slot ad-slot-horizontal">`, before footer

## SAFETY CHECKS

Before deploying:
- ✅ Tested on one file locally first
- ✅ User explicitly approved the test result
- ✅ `seo-maintenance.py --all` ran successfully
- ✅ sitemap.xml has 72+ URLs
- ✅ rss.xml has 50 articles
- ✅ Old ad terms (Partner Offer, noklnk, PerformCB) absent from test file
- ✅ New ad terms present in test file
- ✅ Git committed before deploy
