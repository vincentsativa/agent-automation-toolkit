# Link Verification and Internal Link Discovery

Companion to the batch extraction pattern in SKILL.md. Covers the two link jobs
that run before shipping any cited report or article: verifying external sources,
and discovering internal link targets on a site the agent cannot crawl by guesswork.

## Verify externally, not by status code

A URL is verified when a real browser reads back the expected headline and
byline. It is NOT verified by:

- an HTTP status from `curl`/`urllib` (WAF-fronted publishers refuse scripted
  clients while serving the page fine to a browser; a 403 there proves nothing)
- the URL string looking plausible, matching a slug, or matching a headline the
  agent already has from a search result
- a redirect resolving to "somewhere on the right site", a generic hub, tag
  page, or newsroom index is a FAILED citation link even though it returns 200

## A JavaScript-shell publisher answers 200 on every path, so a 200 proves nothing there

Some vendor blogs and marketing sites serve one client-side app at every URL, and the app itself can fail while the server still returns 200. The measured case is Google Cloud Blog: `curl`, the site's own RSS feed, and the automation browser all return HTTP 200 with `Content-Type: text/html` and the generic `<title>Google Cloud Blog</title>`, the server-rendered body holds only the nav shell, and the browser sometimes renders `There's been an error loading the blog` in place of the post. Because every path including a nonexistent one answers the same way, a status code, a feed entry, or a title of `Google Cloud Blog` is not evidence that the specific story exists.

Two secondary reads verify the specific page, and both are cheap:

1. **Sibling-page anchor.** Open a related page in the same family that does render (the technical deep dive next to the announcement, a customer story, a docs page) and read its anchors filtered to the target URL. The anchor text carries the real headline, so the read confirms the URL and the title together. This also proves the URL is not a typo in the draft.

```python
links = js("JSON.stringify(Array.from(document.querySelectorAll('a'))"
            ".map(a=>[a.href,a.innerText.slice(0,90)])"
            ".filter(x=>x[0].indexOf('<the-slug-fragment>')>-1))")
```

2. **Wayback capture.** Fetch the archived copy of the same URL and read its `<title>`, which is the live headline at capture time. The availability API confirms the page was really served, and the CDX index shows every capture date, which also dates the launch:

```bash
curl -s --max-time 25 "http://archive.org/wayback/available?url=<host/path>"
curl -sL --max-time 40 "http://web.archive.org/web/2026/<full-url>" -o wb.html
curl -s --max-time 25 "https://web.archive.org/cdx/search/cdx?url=<host/path>&output=json&limit=5"
grep -oE '<title>[^<]*</title>' wb.html | head -2
```

Report the evidence per URL: name which links were confirmed by a live page render, which by a sibling anchor, and which by archive, and say so in the entry. Never upgrade a shell-only URL to verified on its status code, and never drop a real source because the shell would not render.

## A failed navigation is often a host form, not a dead link

Before recording any source as broken, retry it in the canonical form: add `www.`
when the publisher redirects to it, and add the trailing slash on a CMS path.
Bare-domain and slash-less forms of the same article fail to navigate while the
`www`-plus-slash form loads the exact page with headline and byline intact. Two
sources in one sweep failed on the form the article cited and read back clean on
the normalized form, with no change to the article itself. Report the normalized
URL in the BACKLINK OPPORTUNITIES list and say in the entry what the correct form
is, so the writer does not paste the failing variant back in.

Order of operations for a flagged source: normalize the host form first, retry in
a fresh named session second, read back title and opening text third. Only a URL
that fails all three is actually broken.

## Read the submission AND revision dates off an arXiv abstract while verifying

An arXiv abstract page prints both ("Submitted on 1 Apr 2026 (v1), last revised
29 Sep 2026 (this version, v4)"), and that text already sits inside the body read
the verification returns, so capturing it costs nothing. Capture both for every
arXiv citation and put both in the report. A paper submitted months ago but
revised days ago carries a fresh first-mover window, and dating the opportunity
off the original submission makes a live opening read as stale. The revision date
starts the clock; the submission date is provenance. The same holds for a
materially updated vendor announcement or a versioned benchmark.

## Run every browser read before the close, and get unknown target lists from a non-browser tool

Order the phases so nothing needs the automation Chrome after the kill script
runs. Source verification, internal-link candidate verification, and any other
read all belong above the close; a candidate discovered after the close costs a
full relaunch (Chrome start plus redefinition of the helper globals) and
invalidates the close-then-verify sequence already reported done.

A phase whose targets are not yet known does not have to be a browser phase
first. The sitemap fetch is a plain `curl` and needs no browser, so build the
internal candidate list from it FIRST, then verify those candidates in the
session already open for the external sources. Two `verify()` calls in one
session cost a round trip each; a second Chrome launch is the avoidable cost.

## A citation that redirects to the vendor's product domain should be shipped in the destination form

When a source URL resolves through a redirect onto the vendor's newer or primary
domain, record the resolution and ship the destination URL. Read `location.href`
after navigation, not just `document.title`: a page that reads back the correct
headline can still have moved to a different host, and the reader following the
original URL pays a redirect the writer never intended. Report the swap in the
backlink entry by naming both forms, so the writer does not paste the redirecting
variant back in.

A redirect to the correct page on the correct vendor domain is a PASS, not a
broken link: keep the source, state the canonical form. This is distinct from the
generic-hub failure above, where a redirect lands the reader on an index with no
story at all.

## A source named without a URL is resolved by site search, then read back

Drafts routinely cite an outlet and a headline but no link ("TechCrunch: '<headline>' (September 22, 2026)"). Do not ship the report with the entry incomplete and do not guess a slug from the headline: CMS slugs carry a date segment and an abbreviated title that rarely match the prose headline.

Procedure for each URL-less source:

1. Navigate to the publisher's own search (`https://<site>/?s=<key+terms>`) rather than a web search engine. The site's search returns its real URLs and the exact headline text.
2. Pull candidate links with a DOM read filtered to the site's own article path, so nav and ad links drop out:

```python
links = js('''(() => {
  const a = Array.from(document.querySelectorAll("a")).map(x=>[x.innerText.trim(), x.href])
    .filter(p => p[1] && p[1].indexOf("techcrunch.com/2026") > -1 && p[0].length > 20);
  return JSON.stringify(a.slice(0,25));
})()''')
```

3. Match the returned headline against the cited one and read back the page title before using the URL. Record the URL in the BACKLINK OPPORTUNITIES entry, and note when the real publication date differs from the date the draft carried.

The filter string is the site's article-path prefix, so change it per publisher. This resolves the entry honestly instead of leaving the writer with a source name and no way to link it.

## Audit the DRAFT's own source list, not just your own citations

Every URL that ships in a draft's SOURCES block becomes a live link on the
published page, and the draft author is the least likely person to have opened
it. Sweep the draft's sources with the same specific-story standard applied to
your own, and put every correction in the report so the writer sees the swap.

Two failure shapes recur, and both need a replacement URL found, not just a flag:

- **A bare domain where the story URL exists.** The draft cites the outlet name
  and links `https://www.<outlet>.com`. The story URL usually resolves in one
  search. Ship the story URL in the BACKLINK OPPORTUNITIES entry and say in the
  entry that the draft pointed at the homepage.
- **A URL truncated mid-slug, or a headline that does not resolve on the outlet's
  own domain.** CMS slugs carry a date segment plus an abbreviated title, and a
  hand-written or copy-shortened slug 404s (`Page Not Found (404)` with the
  outlet's own title is the confirmation, not a block page). Find the working
  story URL, and note when the live on-page headline differs in wording from the
  headline the draft carried, so the writer does not "correct" the URL back.

Also worth recording from the audit: a draft's headline for a syndicated story
routinely differs from the on-page headline of the outlet it points at. State it
in the entry rather than silently keeping either form.

**An entry with NO URL at all is a defect of the same class, and it cannot be
fixed by finding a better link for it.** Drafts carry two shapes of it: a source
named only as a database or tracker ("Rapid7 vulnerability database: CVE-...")
with no link, and an entry naming an internal pipeline as if it were a public
source ("TensorFeed daily report" and its theme note). Resolve the first to the
vendor's own advisory page for that CVE at write time, or fold the claim into a
neighbouring citation that does carry a verified URL and drop the bare entry. For
the second, say plainly that it is internal research rather than a public source
and tell the uploader to remove it from the public SOURCES block, unless a public
artifact exists to link. Shipping either shape unlinked puts a dead citation on
a published page and a reader finds it the same week.

**When the citation's headline and the page's headline disagree, reword the
anchor rather than quote a headline that is not on the page.** A live URL can
serve the correct publisher and the correct story while carrying a different
headline than the one the draft quotes: a syndicated or search-index headline
often differs from the on-page title, and occasionally the page has been
retitled since. Read `document.title` during verification, compare it against the
cited headline character for character, and when they differ, record the
headline actually read back in the report and direct the writer to describe the
source in the anchor text ("the protocol-pivoting research") instead of quoting a
headline the page does not carry. A live URL with a mismatched quoted headline is
a citation error even though every liveness check passes.

## Resolving a blocked outlet's story URLs through a site-scoped search

When the target outlet blocks every automated read (Akamai `Access Denied`,
DataDome interstitial), the story URL can still be recovered from the search
index, which is enough for a citation and does not require a page read:

```bash
scrapling extract get "https://lite.duckduckgo.com/lite/?q=site%3A<domain>+<topic+words>" ddg.txt
# then read the plain-text URL list back out of ddg.txt
grep -oiE "<domain>[^\"'< ]{0,160}" ddg.txt | sort -u
```

This returns real article URLs as text, including the exact slug the outlet will
not serve to the agent. Use it when a blocked outlet has no working site search,
or when its own search is behind the same wall. It also surfaces sibling
coverage on the same topic, which is where a machine-verified alternative for a
blocked citation usually comes from.

## When the lite index returns nothing, drive a search engine in the automation browser and decode the redirect wrapper

The lite endpoint is a thin index and comes back empty for some queries (an
institutional press release in another language, a niche story) while a full
engine has the page. When it returns nothing, run the search in the automation
browser and read the result anchors:

```python
new_tab("https://www.bing.com/search?q=" + q.replace(" ", "+"))
wait_for_load(); time.sleep(3)
out = js("(() => Array.from(document.querySelectorAll('#b_results > li.b_algo')).slice(0,8).map(li => {const a=li.querySelector('h2 a'); return (a? a.href : '') + ' :: ' + (a? a.innerText : '');}).join('\\n'))()")
```

**The hrefs come back redirect-wrapped, and the real target is base64 inside the
wrapper.** A result href reads `https://www.bing.com/ck/a?...&u=a1aHR0cHM6...&ntb=1`:
the `u` parameter carries the destination URL as URL-safe base64 behind a
literal `a1` sentinel. Strip the sentinel, decode, and the exact story or
press-release URL falls out:

```python
import base64, re
def unwrap(href):
    m = re.search(r"[?&]u=a1([A-Za-z0-9_\-=]+)", href)
    if not m:
        return href
    s = m.group(1)
    s += "=" * (-len(s) % 4)
    return base64.urlsafe_b64decode(s).decode("utf-8", "replace")
```

This is how a wire rewrite becomes the primary page it reports on: decoding the
`u` parameter behind a syndicated business story recovered the institute's own
press-release URL for the same figures, and beside a wire auction story it
recovered the outlet's own write-up. A decoded URL is DISCOVERY, not
verification: open it and read `document.title` plus the opening body text
before it goes into a report, exactly as for any other candidate.

## A PDF citation is verified by its response headers, not by a DOM read

PDF sources (vendor technical reports, papers served from a CDN) have no
readable `document.title` and an empty body text, so a browser read returns a
blank title and looks exactly like a failed fetch. It is not: confirm it with the
HTTP response instead, and say so in the report.

```bash
curl -sI --max-time 25 "<pdf-url>" | head -5
# HTTP/1.1 200 OK
# Content-Type: application/pdf
# Content-Length: 342639
```

A `200` with `Content-Type: application/pdf` and a plausible `Content-Length`
verifies a PDF citation. Never drop a PDF source for returning no title, and
never record it as verified without the header read. State the evidence in the
entry (status, content type, byte length) so the writer can see why a page with
no headline still counts as verified.

## Internal link discovery: check for a separate content subdomain before
concluding the site is empty

The trap: a site's main sitemap lists only its navigation pages (home, about,
tutorials, maybe a subdomain pointer) and none of its articles, so crawling it
to build an internal-link map returns a handful of URLs and reads as "this site
has almost no content." The articles live elsewhere.

For PhantomByte specifically, the topology is:

- `https://phantom-byte.com/sitemap.xml`, navigation only, no articles
- `https://articles.phantom-byte.com/sitemap.xml`, 200+ article URLs, the real
  content index

Procedure for any site where the main sitemap comes back thin:

1. Fetch the main sitemap and count the URLs. A count in the single digits for a
   site with published articles is the signal to keep looking.
2. Pull the URLs, and follow any that point at a separate subdomain or path as
   its own sitemap.
3. Fetch that sitemap and regex every `<loc>` into a flat list of candidate slugs.
   A plain `curl -s <sitemap-url> -o out.xml` plus a regex over the file is the
   simplest fetch that works for PhantomByte (a static sitemap served to any
   client), and it avoids depending on a scrapling-capable interpreter being on
   PATH. Reach for scrapling only when curl returns something that is not the
   XML (a challenge page or an empty body); never report the sitemap as empty off
   a zero-byte fetch without checking which of the two you got.
4. Filter candidate slugs against the concepts of the piece being written.
5. **Fetch each filtered candidate and confirm its `<title>` matches the slug**
   before recommending it. Titles are the ground truth; a slug can be stale,
   duplicated across a redesign, or point at a different piece than its words
   suggest.
6. Report each internal link as real anchor text plus the exact paragraph of the
   source article it attaches to. "Cross-link to related articles" is not
   actionable and produces no links.

## Slug triage heuristics

Slug filtering is a first pass, not a decision. Cheap signals that a slug is
topical: shared domain vocabulary with the source article (the same mechanism,
vendor, or framework name), a numbered NOTE reference if the source cites notes
by number, and a descriptive phrase rather than a keyword string.

Expect junk in the filter output. Slug keyword matching over a large archive
also catches drafts, redesigned variants sharing one topic (`-redesign-v1`,
`-v2`, `-v3`), and pages whose slug keyword appears only incidentally. The title
read in step 5 is what separates these from real targets.

## A sweep that reports 100% errors is your parsing bug, not a site block

Two scrapling-API traps turn a working sweep into an all-errors report, and both
look like the target site refusing you:

- **`css("x::text")` returns `Selector` objects, not strings.** Calling
  `.strip()` or any string method on the result raises `'Selector' object has no
  attribute 'strip'`. Use `.get()` for one value, `.getall()` for a list, or wrap
  in `str(...)` first. Inside a per-URL `try/except` this fires for every URL at
  once, so the entire sweep returns `ERR` while the pages loaded perfectly.
- **`page.text` can be length 0 on an HTTP 200 while the parse still works.**
  XML sitemaps are the common case: status 200, `len(page.text) == 0`, and yet
  `page.css('loc::text')` returns the full URL list and `page.body` holds the raw
  bytes. Never treat an empty `.text` as a failed fetch.

Rule: when a sweep flags every URL, read the per-item error text before dropping
or replacing a single link. An exception message naming your own selector code is
a parser bug. Only a page that loads and reads back the wrong headline is a
citation problem.

END OF LINK VERIFICATION NOTES
