#!/usr/bin/env python3
"""Google Analytics 4 Data API CLI for the PhantomByte property.

Auth: service account C:\\Users\\<user>\\workspace\\credentials\\gsc-service-account.json
      ([REDACTED_EMAIL]),
      GA4 Viewer on properties/523444175 (account 383551867 SATIVA AI Analytics).
      Scope analytics.readonly. analyticsdata and analyticsadmin APIs are enabled
      in project gen-lang-client-0237860564.

Run with the deps in a throwaway env:
  uv run --quiet --with google-auth --with requests python ga4.py properties
  uv run --quiet --with google-auth --with requests python ga4.py report --dimensions pagePath --metrics sessions,activeUsers,engagedSessions,engagementRate,averageSessionDuration --days 28
  uv run --quiet --with google-auth --with requests python ga4.py report --dimensions sessionSourceMedium --metrics sessions,engagedSessions --days 28 --limit 100
  uv run --quiet --with google-auth --with requests python ga4.py realtime --metrics activeUsers --dimensions country

Commands:
  properties  list GA4 accounts/properties the service account can read (Admin API)
  report      runReport: --dimensions, --metrics (comma lists), --start/--end (YYYY-MM-DD) or --days N
              (default 28, ending yesterday) or --months N, --limit N, --filter dimension:expression
              (exact string match), --sort metric|date, --out FILE.csv, --json
  realtime    runRealtimeReport: --metrics (default activeUsers), --dimensions, --limit, --out, --json

Notes:
  - Property timezone Etc/GMT+5. The date dimension returns YYYYMMDD. Standard reports lag
    up to 24-48 hours; realtime is the last 30 minutes.
  - GA4 is client-side JS: AI crawlers and some bots never fire the tag, so server-side
    traffic is undercounted. Use GSC for visibility.
  - GA4 has no keyword/query data of its own; keyword demand stays in GSC.
"""

import argparse
import csv
import datetime
import json
import sys

CREDENTIALS_FILE = r"C:\Users\<user>\workspace\credentials\gsc-service-account.json"
SCOPES = ["https://www.googleapis.com/auth/analytics.readonly"]
DEFAULT_PROPERTY = "523444175"
DATA_API = "https://analyticsdata.googleapis.com/v1beta"
ADMIN_API = "https://analyticsadmin.googleapis.com/v1beta"


def _session():
    from google.auth.transport.requests import Request
    from google.oauth2 import service_account
    import requests

    creds = service_account.Credentials.from_service_account_file(CREDENTIALS_FILE, scopes=SCOPES)
    creds.refresh(Request())
    return requests.Session(), {"Authorization": "Bearer " + creds.token}


def cmd_properties(_args):
    s, h = _session()
    r = s.get(f"{ADMIN_API}/accountSummaries", headers=h)
    r.raise_for_status()
    for acc in r.json().get("accountSummaries", []):
        print(f"{acc.get('account')}\t{acc.get('displayName')}")
        for p in acc.get("propertySummaries", []):
            print(f"  {p.get('property')}\t{p.get('displayName')}\t{p.get('propertyType')}")


def _date_range(args):
    end = datetime.date.fromisoformat(args.end) if args.end else datetime.date.today() - datetime.timedelta(days=1)
    if args.start:
        start = datetime.date.fromisoformat(args.start)
    elif args.months:
        y, m = end.year, end.month - args.months
        while m <= 0:
            m += 12
            y -= 1
        start = datetime.date(y, m, min(end.day, 28))
    else:
        start = end - datetime.timedelta(days=args.days - 1)
    return start.isoformat(), end.isoformat()


def _emit(resp, args, start=None, end=None):
    dims = [d["name"] for d in resp.get("dimensionHeaders", [])]
    mets = [m["name"] for m in resp.get("metricHeaders", [])]
    rows = []
    for row in resp.get("rows", []):
        dvals = [v.get("value", "") for v in row.get("dimensionValues", [])]
        mvals = [v.get("value", "") for v in row.get("metricValues", [])]
        rows.append(dvals + mvals)
    if args.json:
        print(json.dumps(resp, indent=2))
        return
    out = sys.stdout
    fh = None
    if args.out:
        fh = open(args.out, "w", newline="", encoding="utf-8")
        out = fh
    w = csv.writer(out)
    w.writerow(dims + mets)
    w.writerows(rows)
    if fh:
        fh.close()
        print(f"{len(rows)} rows -> {args.out}" + (f" ({start} to {end})" if start else ""), file=sys.stderr)
    elif not rows:
        print("no rows for that range/filter", file=sys.stderr)


def cmd_report(args):
    s, h = _session()
    start, end = _date_range(args)
    dims = [d.strip() for d in args.dimensions.split(",") if d.strip()]
    mets = [m.strip() for m in args.metrics.split(",") if m.strip()]
    body = {
        "dateRanges": [{"startDate": start, "endDate": end}],
        "dimensions": [{"name": d} for d in dims],
        "metrics": [{"name": m} for m in mets],
        "limit": str(min(args.limit, 250000)),
    }
    if args.filter:
        dim, expr = args.filter.split(":", 1)
        body["dimensionFilter"] = {
            "filter": {"fieldName": dim, "stringFilter": {"matchType": "EXACT", "value": expr}}
        }
    if args.sort:
        field = args.sort
        if field in mets:
            body["orderBys"] = [{"metric": {"metricName": field}, "desc": True}]
        elif field in dims:
            body["orderBys"] = [{"dimension": {"dimensionName": field}}]
        else:
            body["orderBys"] = [{"metric": {"metricName": mets[0]}, "desc": True}]
    elif "date" in dims:
        body["orderBys"] = [{"dimension": {"dimensionName": "date"}}]
    url = f"{DATA_API}/properties/{args.property}:runReport"
    r = s.post(url, headers=h, json=body)
    if r.status_code != 200:
        print(r.text, file=sys.stderr)
        r.raise_for_status()
    _emit(r.json(), args, start, end)


def cmd_realtime(args):
    s, h = _session()
    dims = [d.strip() for d in args.dimensions.split(",") if d.strip()]
    mets = [m.strip() for m in args.metrics.split(",") if m.strip()]
    body = {
        "dimensions": [{"name": d} for d in dims],
        "metrics": [{"name": m} for m in mets],
        "limit": str(min(args.limit, 250000)),
    }
    url = f"{DATA_API}/properties/{args.property}:runRealtimeReport"
    r = s.post(url, headers=h, json=body)
    if r.status_code != 200:
        print(r.text, file=sys.stderr)
        r.raise_for_status()
    _emit(r.json(), args)


def main():
    p = argparse.ArgumentParser(description="Google Analytics 4 Data API CLI (PhantomByte)")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("properties").set_defaults(func=cmd_properties)

    rp = sub.add_parser("report")
    rp.add_argument("--property", default=DEFAULT_PROPERTY)
    rp.add_argument("--dimensions", default="pagePath", help="comma list: date,pagePath,pageTitle,landingPage,sessionSourceMedium,sessionSource,sessionDefaultChannelGroup,deviceCategory,country")
    rp.add_argument("--metrics", default="sessions,activeUsers", help="comma list: sessions,totalUsers,activeUsers,newUsers,engagedSessions,engagementRate,averageSessionDuration,screenPageViews,keyEvents")
    rp.add_argument("--start", help="YYYY-MM-DD")
    rp.add_argument("--end", help="YYYY-MM-DD (default yesterday)")
    rp.add_argument("--days", type=int, default=28, help="range length when --start is not given (default 28)")
    rp.add_argument("--months", type=int, help="range length in months instead of --days")
    rp.add_argument("--limit", type=int, default=1000)
    rp.add_argument("--filter", help="dimension:expression, exact match, e.g. pagePath:/some-article.html")
    rp.add_argument("--sort", help="metric name (desc) or dimension name (asc)")
    rp.add_argument("--out", help="write CSV to this path")
    rp.add_argument("--json", action="store_true")
    rp.set_defaults(func=cmd_report)

    rt = sub.add_parser("realtime")
    rt.add_argument("--property", default=DEFAULT_PROPERTY)
    rt.add_argument("--dimensions", default="", help="comma list, e.g. country")
    rt.add_argument("--metrics", default="activeUsers", help="comma list")
    rt.add_argument("--limit", type=int, default=1000)
    rt.add_argument("--json", action="store_true")
    rt.add_argument("--out", help="write CSV to this path")
    rt.set_defaults(func=cmd_realtime)

    args = p.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
