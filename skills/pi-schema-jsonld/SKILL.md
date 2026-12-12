---
name: schema-jsonld
description: Add, correct or inspect the Schema.org JSON-LD on articles.phantom-byte.com. Use whenever Vinny says "schema", "add to the schema", "json-ld", "structured data", "sameAs", "@graph", "Organization/Person schema", "knowledge panel", "add my <url> to the schema", or hands over a profile/store URL to be added for SEO/AEO/GEO. Owns the @graph block, the template, the migration script, the deploy and the live verification.
---

# Schema JSON-LD (articles.phantom-byte.com)

## What the pages carry now

Every article page has exactly one `<script type="application/ld+json">` in `<head>`:

```
@graph: [ Organization @id=https://phantom-byte.com/#organization,
          Person       @id=https://vincentsativa.com/#person,
          TechArticle  (headline, description, datePublished, dateModified, url,
                        author -> Person @id, publisher -> Organization @id,
                        isBasedOn -> agent-automation-toolkit repo) ]
```

Pages with an FAQ also keep a **second, separate** `FAQPage` block. Leave it alone; it is not part of the `@graph`.

Current `sameAs` on BOTH Organization and Person (they are deliberately identical):

```
https://github.com/vincentsativa
https://dev.to/phantom-byte
https://x.com/PhantomByteAI
https://www.pinterest.com/PhantomByteAI/
https://www.linkedin.com/in/vinny-barreca-12b3ba23/
https://phantombyteai.gumroad.com/
```

`https://phantom-byte.com` is the Organization's `url`, not a `sameAs`. `https://x.com/PhantomByteAI` is already in `sameAs`, do not add it twice.

## Where the truth lives (three files, all must change together)

| Path | Role |
|---|---|
| `C:/Users/<user>/workspace/articles/jsonld_graph.py` | **Source of truth.** `ORG`, `PERSON`, `graph()`, `dump()`, `render_block()`, `values()`, `fill()`, `validate()`. |
| `C:/Users/<user>/workspace/articles/article-template-new.html` | The layout. Literal block at the old `{{JSONLD}}` slot, lines ~28-84, with `{{ARTICLE_TITLE_JSON}}`, `{{ARTICLE_DESCRIPTION_JSON}}`, `{{ARTICLE_DATE_ISO_JSON}}`, `{{ARTICLE_DATE_MODIFIED_JSON}}`, `{{ARTICLE_CANONICAL_URL_JSON}}` and a `{{FAQ_JSONLD}}` slot after it. |
| `C:/Users/<user>/workspace/articles/scripts/jsonld-apply-graph.py` | Idempotent migration. Reads each page's existing TechArticle fields, rewrites only that one `<script>`, keeps FAQ blocks byte-identical, refuses a write if anything outside the block changes. |

There is no other schema generator. `seo-maintenance.py` does sitemap/RSS/llms only and never touches JSON-LD. `build-template.py` built the template once from the V1 redesign file and is not the per-article generator.

## Adding or correcting a URL (the usual job)

1. **Edit the lists in `jsonld_graph.py`**, `ORG` and `PERSON` both, same order, same entries.
2. **Edit the two literal `sameAs` arrays in `article-template-new.html`** (Organization one is anchored by `"url": "https://phantom-byte.com"`, the Person one by `"worksFor"`). Both, or the next article ships an inconsistent graph.
3. **Rewrite the 282 live pages:**
   ```bash
   cd C:/Users/<user>/workspace/articles
   python scripts/jsonld-apply-graph.py --dry-run   # expect: rewritten: 282, failed: 0
   python scripts/jsonld-apply-graph.py
   ```
   The script rebuilds each block from `jsonld_graph.graph()`, so the edit in step 1 propagates without touching a single page by hand.
4. **Verify locally**, every page parses, every Organization+Person node carries the new entry, count = 282 × 2 = 564:
   ```bash
   cd C:/Users/<user>/workspace/articles && python - <<'EOF'
   import glob,json,re
   LD=re.compile(r'<script type="application/ld\+json">(.*?)</script>',re.S)
   skip={'index.html','test.html','privacy.html','terms.html','article-5-temp.html','article-template.html','article-template-v2.html','article-template-v2-COPY.html','article-template-v2-BACKUP-2026-03-28.html','verify-systems.html','verifying-agents-redesign-v1.html','verifying-agents-redesign-v2.html','verifying-agents-redesign-v3.html','verifying-agents-is-now-harder-than-generating-them.html','pinterest-0a0d4.html','index-LEGACY-BACKUP.html','index-template.html'}
   WANT='<NEW-URL>'; n=0; bad=0
   for f in [x for x in sorted(glob.glob('*.html')) if x not in skip]:
       for b in LD.findall(open(f,encoding='utf-8').read()):
           try: d=json.loads(b)
           except Exception: bad+=1; continue
           for node in d.get('@graph',[d]):
               if node.get('@type') in ('Organization','Person') and WANT in node.get('sameAs',[]): n+=1
   print('nodes with new url:',n,'expected 564  invalid blocks:',bad)
   EOF
   ```
5. **Deploy** (a git push does NOT deploy this site):
   ```bash
   cd C:/Users/<user>/workspace/articles
   gcloud builds submit --config cloudbuild.yaml
   ```
6. **Verify live on all 282 URLs** (never spot-check and claim "all"):
   ```bash
   cd C:/Users/<user>/workspace/articles && sleep 25 && python - <<'EOF'
   import glob,json,re,urllib.request
   from concurrent.futures import ThreadPoolExecutor
   LD=re.compile(r'<script type="application/ld\+json">(.*?)</script>',re.S)
   skip={'index.html','test.html','privacy.html','terms.html','article-5-temp.html','article-template.html','article-template-v2.html','article-template-v2-COPY.html','article-template-v2-BACKUP-2026-03-28.html','verify-systems.html','verifying-agents-redesign-v1.html','verifying-agents-redesign-v2.html','verifying-agents-redesign-v3.html','verifying-agents-is-now-harder-than-generating-them.html','pinterest-0a0d4.html','index-LEGACY-BACKUP.html','index-template.html'}
   WANT='<NEW-URL>'
   files=[f for f in sorted(glob.glob('*.html')) if f not in skip]
   def check(f):
       try:
           b=urllib.request.urlopen(urllib.request.Request('https://articles.phantom-byte.com/'+f,headers={'Cache-Control':'no-cache','User-Agent':'schema-check'}),timeout=30).read().decode('utf-8','replace')
           hits=0
           for blk in LD.findall(b):
               d=json.loads(blk)
               for node in d.get('@graph',[d]):
                   if node.get('@type') in ('Organization','Person') and WANT in node.get('sameAs',[]): hits+=1
           return (f,hits)
       except Exception as e: return (f,'ERR '+str(e)[:40])
   with ThreadPoolExecutor(16) as ex: r=list(ex.map(check,files))
   print('live:',len(files),'nodes with url:',sum(x[1] for x in r if isinstance(x[1],int)),'failures:',[x for x in r if x[1]!=2][:5])
   EOF
   ```
7. **Back up to GitHub** (backup, not deployment):
   ```bash
   cd C:/Users/<user>/workspace/articles
   git add -- *.html article-template-new.html jsonld_graph.py scripts/jsonld-apply-graph.py
   git commit -m "seo: <what changed>"
   git push origin main
   ```

## Building a new article

Fill the five `*_JSON` placeholders with **serialized strings**, never raw text:

```python
import jsonld_graph as jg
page = jg.fill(template_html, title=H1, description=META_DESC,
               date_published=DATE_ISO, date_modified=DATE_ISO, url=canonical,
               faq_html="")   # faq_html = a full <script type="application/ld+json">FAQPage…</script> or ""
```
`jg.fill()` raises if a placeholder is missing or left unfilled. For a page that skipped the template, use `jg.render_block(...)` and replace the single existing block. Then `jg.validate(page)`, it must report `Organization, Person, TechArticle`.

## Rules that keep it valid

- **Every dynamic value goes through `json_str()` / `json.dumps`.** The dump also escapes `<`, `>`, `&` to `\u003c`, `\u003e`, `\u0026`, so a `"</script>"` inside a headline cannot close the element. Never splice a raw title into the block.
- **Organization and Person `sameAs` stay identical.** Adding to one and not the other is the mistake that produces an inconsistent graph across 282 pages.
- **`sameAs` takes identity URLs, not app routes.** A profile URL (`/in/vinny-barreca-12b3ba23/`) is an identity; a generic feed URL (`/feed/foryou/`) is not and does nothing for entity matching. If a supplied link is a feed, home page or app route, say so in the reply while adding exactly what was ordered.
- **FAQPage stays its own block.** Do not fold it into `@graph`, do not delete it.
- **`isBasedOn` stays** `https://github.com/vincentsativa/agent-automation-toolkit` per Vinny's requested structure.
- The migration asserts nothing outside the one `<script>` changed; if it reports `changed content outside the block`, stop and read the page instead of forcing the write.

## Known state (baseline, 2026-12-06)

- 282 article pages carry `@graph`; 47 also carry `FAQPage`; 0 unparseable blocks.
- `pinterest-0a0d4.html` has no JSON-LD (verification file); `index.html`, `test.html`, `privacy.html`, `terms.html`, the `article-template*` files, `verify-systems.html`, `verifying-agents-redesign-v*` and `index-*-BACKUP/template` are intentionally out of the migration set.
- Cloud Run service `articles`, project `gen-lang-client-0237860564`, region `us-central1`, built by `cloudbuild.yaml`.
- `C:/Users/<user>/.pi/agent/skills/process-article/SKILL.md` still documents the old `{{JSONLD}}` fill slot; that doc is stale and this skill's §Building a new article is the current contract.

## Report format

Status line, then the numbers: pages rewritten, nodes carrying the entry (expect 564), invalid blocks, live-crawl result, deploy build id, commit sha. One line for anything spotted outside the job.
