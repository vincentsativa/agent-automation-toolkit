---
name: osm-overpass
description: Query OpenStreetMap live data through the Overpass API, businesses, POIs, categories, addresses, opening hours, brand density and competitor counts for any bbox or named area. Includes a failover client script and a ready-made query cookbook. Use for local SEO/GEO work, market maps, competitor density, and any "who is in this area / how many of X are here" question.
---

# OpenStreetMap Overpass API

Overpass is a query engine over the live OpenStreetMap planet. It answers
"what is in this area, with which tags", POIs, shops, businesses, addresses,
roads, boundaries, for the whole world, free, no key.

Client script: `scripts/overpass.py` (stdlib only, no install).
Query cookbook: `references/overpass-ql-cookbook.md`.

## Five rules that decide whether a query works

1. **Bounding box order is `south,west,north,east`**, min lat, min lon, max
   lat, max lon. Latitude first. Reversing it silently returns nothing.
2. **The query goes in a POST body field named `data`.** Long queries in a GET
   URL get truncated or 400. The script always POSTs.
3. **Send a User-Agent.** Script does it. Bare `curl` gets banned-page HTML.
4. **A mirror's status code is not its health.** All mirrors answer `200` with
   an HTML page containing `runtime error`, `permanently banned` or
   `Query timed out` when they are broken. Judge the body.
5. **Always cap the output**: `out center tags 100;`, never a bare `out;` on a
   tag query, and always `[timeout:60]` or more in the query header.

## Start here

```bash
cd <this skill>/scripts

# which mirrors are alive right now (run this first, it costs 5 seconds)
python overpass.py --status

# fastest path to data: bbox + tag filters (ANDed), CSV out
python overpass.py --bbox 40.70,-74.02,40.75,-73.97 --tag amenity=cafe --tag name \
                   --limit 100 --format csv

# raw Overpass QL when you need counts, grouping, areas or multiple selectors
python overpass.py -q '[out:json][timeout:120];nwr["shop"="bakery"](38.72,-9.15,38.73,-9.13);out center tags 200;' \
                   --format count
```

# cheap sizing check before any prospect or lead plan: count only, no elements pulled
python overpass.py -q '[out:json][timeout:90];nwr["shop"="hairdresser"]["website"](40.50,-73.60,40.99,-71.85);out count;' \
                   --format json
# the reply holds one element of type "count" with tags.total; add ["website"] to get the
# share that actually has a site to scan

Formats: `json` (raw Overpass reply), `csv` (one row per element, all tags as
columns), `geojson` (Point features, for maps), `count` (just the number).
Useful flags: `--endpoint URL` to pin a mirror, `--timeout 180` for heavy
queries, `--file query.overpassql` for long queries.

## Mirrors, check, never assume

Preferred order in the script:

| mirror | coverage | behaviour seen 2026-12-12 |
|---|---|---|
| `overpass-api.de` | world (primary) | correct data, but frequently at capacity: 502, or connects then stalls for 40s |
| `overpass.private.coffee` | world | answered an HTML page with `runtime error: ... /opt/osm/db//osm3s_osm_base`, no data behind it |
| `maps.mail.ru/osm/tools/overpass` | world | correct data, occasional `504` |
| `overpass.kumi.systems` | world | same missing-database HTML error as private.coffee |
| `overpass.osm.ch` | **Switzerland only** | fast and reliable, returns 0 results for any non-Swiss bbox, never conclude "no such places" from this mirror |

So: two of the five are genuinely dead right now, and one is regional. When a
query returns `0 elements`, re-run it against a different mirror
(`--endpoint https://overpass-api.de/api/interpreter`) before believing the
zero. The script already fails over and prints which mirror answered (stderr).

## Cost and etiquette

- One query per question. Cache the result to a file and analyse the file; do
  not re-query to page through results, raise `--limit` instead.
- Heavy query in the middle of the day will queue or 504. Retry once, then use
  another mirror. Never fire the same query in a loop.
- Data is ODbL, © OpenStreetMap contributors. Any published output (page,
  report, article) must carry that attribution, and volunteer-contributed
  fields (`check_date`, `survey`) are dated, not guaranteed current.

## Reading results

- `elements[]` holds `node` / `way` / `relation`. Only nodes carry `lat`/`lon`;
  ways and relations need `out center` and then read `center.lat`/`center.lon`.
  The CSV and GeoJSON outputs already normalise this.
- Tags are free text from volunteers. `amenity`, `shop`, `office`, `craft`,
  `tourism`, `healthcare` are the useful business keys; `brand` and
  `brand:wikidata` are what make brand-density counts honest.
- `name` missing is normal, unnamed POIs and many address nodes have none.
- **US small-business coverage is thin and the `website` tag thinner**, a county-sized box returned 23 of 112 hairdressers and 31 of 78 fitness centres with a `website` tag. Run the `out count` sizing check for the exact category and box before planning a funnel on OSM, and plan a second source or a wider box when the pool is too small; `contact:website` is a separate tag and is not included in a `["website"]` count.

## When it comes back empty or broken

| symptom | cause | fix |
|---|---|---|
| 0 elements, fast reply | bbox order reversed, or regional mirror | check `S,W,N,E`; retry on `overpass-api.de` |
| 0 elements for a big city | query too big for `[timeout]`, mirror silently capped | raise timeout, shrink bbox, add `[maxsize:536870912]` |
| HTML body with `runtime error` | broken mirror | next mirror (script does it) |
| `504` / stalls | mirror at capacity | backoff 30s, next mirror |
| `Query timed out` in JSON `remark` | too much data | smaller bbox, more filters, `out center tags N` |
| `429` | rate limit | stop, wait 60s, one query not two |
| wrong or stale numbers | trusting a table or doc over the API | the live reply is the source; re-query the count in the turn that quotes it |

## For local SEO / GEO work

The questions this answers without any paid tool:

- How many competitors of category X sit inside a 1-mile radius of an address.
- Whether a brand already has a mapped presence in a city (`brand=*` counts).
- Whether a client's address, phone, website and opening hours in OSM match
  their Google Business Profile, mismatches are the ones that leak into
  map results.
- Which categories are missing in an area (gap analysis for a service page).
- Every named POI around a location, as a GeoJSON layer for a map asset.

Ready-made queries for all of the above: `references/overpass-ql-cookbook.md`.
