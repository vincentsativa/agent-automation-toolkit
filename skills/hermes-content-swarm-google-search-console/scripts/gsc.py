#!/usr/bin/env python3
"""Google Search Console API CLI for the PhantomByte properties.

Auth: service account C:\\Users\\<user>\\workspace\\credentials\\gsc-service-account.json
      ([REDACTED_EMAIL]),
      siteOwner on https://articles.phantom-byte.com/, sc-domain:articles.phantom-byte.com,
      sc-domain:phantom-byte.com.

Run with the deps in a throwaway env:
  uv run --quiet --with google-auth --with requests python gsc.py sites
  uv run --quiet --with google-auth --with requests python gsc.py query --dimensions date --months 3
  uv run --quiet --with google-auth --with requests python gsc.py compare --dimension query --days 28 --limit 100
  uv run --quiet --with google-auth --with requests python gsc.py audit --limit 300
  uv run --quiet --with google-auth --with requests python gsc.py inspect https://articles.phantom-byte.com/the-compaction-cliff.html

Commands:
  sites     list properties the service account can read
  query     searchAnalytics.query: --dimensions date,query,page,country,device (comma list),
            --start/--end (YYYY-MM-DD) or --days N or --months N, --limit N, --search-type web|image|video|news|discover,
            --out FILE.csv, --json
  compare   period-over-period diff. Window A is the most recent N days ending today-2, window B is the N days
            before it (or pass --a-start/--a-end/--b-start/--b-end). Dimension is query or page (default page).
            Columns: *_a recent, *_b previous, *_delta = a - b. position_delta > 0 means the site moved DOWN
            (worse); impressions_delta and clicks_delta > 0 means more. --sort position_delta|impressions_delta|
            clicks_delta, --min-impressions N.
  inspect   URL Inspection API for one URL (index status, coverage, canonical, last crawl)
  audit     URL Inspection API over the sitemap's URLs (or --urls FILE), prints coverageState summary and the
            non-PASS URLs. URL Inspection quota is 2,000/day and 600/minute per property.
  sitemaps  list submitted sitemaps and their status for the site

Notes:
  - Data lags 1 to 3 days. Default range ends 2 days before today. GSC dates are Pacific time.
  - searchAnalytics rows are capped: --limit maxes at 25000 and GSC returns at most 1000 query rows per request,
    so broad query pulls may be truncated. Pages and dates return the full set.
  - Index coverage totals (indexed / not indexed counts) are UI only; use audit or inspect for per-URL status.
"""

import argparse
import csv
import datetime
import json
import re
import sys
import time
import urllib.parse

CREDENTIALS_FILE = r"C:\Users\<user>\workspace\credentials\gsc-service-account.json"
SCOPES = ["https://www.googleapis.com/auth/webmasters.readonly"]
DEFAULT_SITE = "https://articles.phantom-byte.com/"
API = "https://www.googleapis.com/webmasters/v3"
INSPECT_API = "https://searchconsole.googleapis.com/v1/urlInspection/index:inspect"


def _session():
    from google.auth.transport.requests import Request
    from google.oauth2 import service_account
    import requests

    creds = service_account.Credentials.from_service_account_file(CREDENTIALS_FILE, scopes=SCOPES)
    creds.refresh(Request())
    return requests.Session(), {"Authorization": "Bearer " + creds.token}


def cmd_sites(_args):
    s, h = _session()
    r = s.get(f"{API}/sites", headers=h)
    r.raise_for_status()
    for e in r.json().get("siteEntry", []):
        print(f"{e['siteUrl']}\t{e.get('permissionLevel')}")


def _date_range(args):
    end = datetime.date.fromisoformat(args.end) if args.end else datetime.date.today() - datetime.timedelta(days=2)
    if args.start:
        start = datetime.date.fromisoformat(args.start)
    elif args.months:
        y, m = end.year, end.month - args.months
        while m <= 0:
            m += 12
            y -= 1
        day = min(end.day, 28)
        start = datetime.date(y, m, day)
    else:
        start = end - datetime.timedelta(days=args.days - 1)
    return start.isoformat(), end.isoformat()


def _fetch_rows(s, h, site, start, end, dims, limit, search_type):
    body = {
        "startDate": start,
        "endDate": end,
        "dimensions": dims,
        "rowLimit": min(limit, 25000),
        "type": search_type,
    }
    url = f"{API}/sites/{urllib.parse.quote(site, safe='')}/searchAnalytics/query"
    r = s.post(url, headers=h, json=body)
    if r.status_code not in (200, 400):
        r.raise_for_status()
    return r.json().get("rows", [])


def cmd_query(args):
    s, h = _session()
    start, end = _date_range(args)
    dims = [d.strip() for d in args.dimensions.split(",") if d.strip()]
    body = {
        "startDate": start,
        "endDate": end,
        "dimensions": dims,
        "rowLimit": min(args.limit, 25000),
        "type": args.search_type,
    }
    if args.filter:
        dim, expr = args.filter.split(":", 1)
        body["dimensionFilterGroups"] = [{"filters": [{"dimension": dim, "operator": "contains", "expression": expr}]}]
    url = f"{API}/sites/{urllib.parse.quote(args.site, safe='')}/searchAnalytics/query"
    r = s.post(url, headers=h, json=body)
    if r.status_code not in (200, 400):
        r.raise_for_status()
    rows = r.json().get("rows", [])
    if args.json:
        print(json.dumps(rows, indent=2))
        return
    out = sys.stdout
    fh = None
    if args.out:
        fh = open(args.out, "w", newline="", encoding="utf-8")
        out = fh
    w = csv.writer(out)
    w.writerow(dims + ["clicks", "impressions", "ctr", "position"])
    for row in rows:
        w.writerow(list(row.get("keys", [])) + [
            row.get("clicks", 0),
            row.get("impressions", 0),
            f"{row.get('ctr', 0) * 100:.2f}%",
            f"{row.get('position', 0):.2f}",
        ])
    if fh:
        fh.close()
        print(f"{len(rows)} rows -> {args.out} ({start} to {end})", file=sys.stderr)
    elif len(rows) == 0:
        print("no rows for that range/filter", file=sys.stderr)


def cmd_compare(args):
    s, h = _session()
    if args.a_start:
        a_start = datetime.date.fromisoformat(args.a_start)
        a_end = datetime.date.fromisoformat(args.a_end)
        b_start = datetime.date.fromisoformat(args.b_start)
        b_end = datetime.date.fromisoformat(args.b_end)
    else:
        a_end = datetime.date.today() - datetime.timedelta(days=2)
        a_start = a_end - datetime.timedelta(days=args.days - 1)
        b_end = a_start - datetime.timedelta(days=1)
        b_start = b_end - datetime.timedelta(days=args.days - 1)
    dim = args.dimension
    rows_a = _fetch_rows(s, h, args.site, a_start.isoformat(), a_end.isoformat(), [dim], args.limit, args.search_type)
    rows_b = _fetch_rows(s, h, args.site, b_start.isoformat(), b_end.isoformat(), [dim], args.limit, args.search_type)

    def index(rows):
        return {r["keys"][0]: r for r in rows}

    ia, ib = index(rows_a), index(rows_b)
    keys = set(ia) | set(ib)
    out_rows = []
    for k in keys:
        a = ia.get(k, {})
        b = ib.get(k, {})
        cla, clb = a.get("clicks", 0), b.get("clicks", 0)
        ima, imb = a.get("impressions", 0), b.get("impressions", 0)
        pa, pb = a.get("position"), b.get("position")
        if max(ima, imb) < args.min_impressions:
            continue
        out_rows.append({
            dim: k,
            "clicks_a": cla, "clicks_b": clb, "clicks_delta": cla - clb,
            "impressions_a": ima, "impressions_b": imb, "impressions_delta": ima - imb,
            "position_a": round(pa, 2) if pa is not None else "",
            "position_b": round(pb, 2) if pb is not None else "",
            "position_delta": round(pa - pb, 2) if (pa is not None and pb is not None) else "",
        })

    def sort_key(r):
        v = r.get(args.sort)
        if v == "" or v is None:
            return float("-inf")
        return float(v)

    out_rows.sort(key=sort_key, reverse=not args.ascending)

    cols = [dim, "clicks_a", "clicks_b", "clicks_delta", "impressions_a", "impressions_b",
            "impressions_delta", "position_a", "position_b", "position_delta"]
    out = sys.stdout
    fh = None
    if args.out:
        fh = open(args.out, "w", newline="", encoding="utf-8")
        out = fh
    w = csv.DictWriter(out, fieldnames=cols)
    w.writeheader()
    for r in out_rows:
        w.writerow(r)
    if fh:
        fh.close()
        print(f"{len(out_rows)} rows -> {args.out} (A {a_start}..{a_end} vs B {b_start}..{b_end})", file=sys.stderr)
    else:
        print(f"# A {a_start}..{a_end} vs B {b_start}..{b_end}", file=sys.stderr)


def _inspect(s, h, url, site):
    r = s.post(INSPECT_API, headers=h, json={"inspectionUrl": url, "siteUrl": site})
    r.raise_for_status()
    return r.json().get("inspectionResult", {}).get("indexStatusResult", {})


def cmd_inspect(args):
    s, h = _session()
    res = _inspect(s, h, args.url, args.site)
    for k in ("verdict", "coverageState", "robotsTxtState", "indexingState", "lastCrawlTime",
              "pageFetchState", "googleCanonical", "userCanonical", "crawledAs"):
        if k in res:
            print(f"{k}: {res[k]}")


def cmd_audit(args):
    s, h = _session()
    urls = []
    if args.urls:
        urls = [u.strip() for u in open(args.urls, encoding="utf-8") if u.strip()]
    else:
        sm = args.sitemap or args.site.rstrip("/") + "/sitemap.xml"
        r = s.get(sm)
        r.raise_for_status()
        urls = re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", r.text)
        urls = [u for u in urls if not u.endswith(".xml")]
    urls = urls[:args.limit]
    summary = {}
    rows = []
    for u in urls:
        res = _inspect(s, h, u, args.site)
        state = res.get("coverageState", "UNKNOWN")
        verdict = res.get("verdict", "UNKNOWN")
        summary[state] = summary.get(state, 0) + 1
        rows.append({
            "url": u,
            "verdict": verdict,
            "coverageState": state,
            "robotsTxtState": res.get("robotsTxtState", ""),
            "pageFetchState": res.get("pageFetchState", ""),
            "lastCrawlTime": res.get("lastCrawlTime", ""),
            "googleCanonical": res.get("googleCanonical", ""),
        })
        time.sleep(0.12)
    print(f"inspected {len(rows)} urls")
    for state, n in sorted(summary.items(), key=lambda kv: -kv[1]):
        print(f"{n}\t{state}")
    bad = [r for r in rows if r["verdict"] != "PASS"]
    print(f"non-PASS: {len(bad)}")
    for r in bad:
        print(f"{r['verdict']}\t{r['coverageState']}\t{r['url']}")
    if args.out:
        with open(args.out, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()) if rows else ["url"])
            w.writeheader()
            w.writerows(rows)
        print(f"rows -> {args.out}", file=sys.stderr)


def cmd_sitemaps(args):
    s, h = _session()
    url = f"{API}/sites/{urllib.parse.quote(args.site, safe='')}/sitemaps"
    r = s.get(url, headers=h)
    r.raise_for_status()
    for sm in r.json().get("sitemap", []):
        print(f"{sm.get('path')}\tlastDownloaded={sm.get('lastDownloaded')}\terrors={sm.get('errors')}\twarnings={sm.get('warnings')}\tcontents={sm.get('contents')}")


def main():
    p = argparse.ArgumentParser(description="Google Search Console API CLI (PhantomByte)")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("sites").set_defaults(func=cmd_sites)

    q = sub.add_parser("query")
    q.add_argument("--site", default=DEFAULT_SITE)
    q.add_argument("--dimensions", default="date", help="comma list: date,query,page,country,device")
    q.add_argument("--start", help="YYYY-MM-DD")
    q.add_argument("--end", help="YYYY-MM-DD (default today-2)")
    q.add_argument("--days", type=int, default=28, help="range length when --start is not given (default 28)")
    q.add_argument("--months", type=int, help="range length in months instead of --days")
    q.add_argument("--limit", type=int, default=1000)
    q.add_argument("--search-type", default="web", choices=["web", "image", "video", "news", "discover"])
    q.add_argument("--filter", help="dimension:expression, contains operator, e.g. query:compaction")
    q.add_argument("--out", help="write CSV to this path")
    q.add_argument("--json", action="store_true")
    q.set_defaults(func=cmd_query)

    c = sub.add_parser("compare")
    c.add_argument("--site", default=DEFAULT_SITE)
    c.add_argument("--dimension", default="page", choices=["query", "page", "country", "device"])
    c.add_argument("--days", type=int, default=28, help="window length; A = last N days ending today-2, B = the N days before")
    c.add_argument("--a-start"); c.add_argument("--a-end"); c.add_argument("--b-start"); c.add_argument("--b-end")
    c.add_argument("--limit", type=int, default=1000)
    c.add_argument("--search-type", default="web", choices=["web", "image", "video", "news", "discover"])
    c.add_argument("--sort", default="position_delta", choices=["position_delta", "impressions_delta", "clicks_delta", "impressions_a", "clicks_a"])
    c.add_argument("--ascending", action="store_true")
    c.add_argument("--min-impressions", type=int, default=0)
    c.add_argument("--out")
    c.set_defaults(func=cmd_compare)

    i = sub.add_parser("inspect")
    i.add_argument("url")
    i.add_argument("--site", default=DEFAULT_SITE)
    i.set_defaults(func=cmd_inspect)

    a = sub.add_parser("audit")
    a.add_argument("--site", default=DEFAULT_SITE)
    a.add_argument("--sitemap", help="sitemap URL (default <site>/sitemap.xml)")
    a.add_argument("--urls", help="file with one URL per line; overrides the sitemap")
    a.add_argument("--limit", type=int, default=300, help="max URLs to inspect (quota 2000/day)")
    a.add_argument("--out", help="write per-URL CSV")
    a.set_defaults(func=cmd_audit)

    sm = sub.add_parser("sitemaps")
    sm.add_argument("--site", default=DEFAULT_SITE)
    sm.set_defaults(func=cmd_sitemaps)

    args = p.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
