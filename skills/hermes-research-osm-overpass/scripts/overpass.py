#!/usr/bin/env python
"""OpenStreetMap Overpass API client with endpoint failover.

Stdlib only (urllib + json). No install step.

Examples
--------
  # raw Overpass QL, JSON out
  python overpass.py --query '[out:json][timeout:60];node["amenity"="cafe"](48.85,2.33,48.87,2.36);out 5;'

  # bbox shortcut: south,west,north,east + tag filters -> CSV
  python overpass.py --bbox 48.85,2.33,48.87,2.36 --tag amenity=cafe --tag name \
                     --limit 50 --format csv

  # which mirrors are alive right now
  python overpass.py --status

Notes
-----
* bbox order is ALWAYS south,west,north,east (min lat, min lon, max lat, max lon).
* Overpass expects the query in an HTTP body field named ``data`` (POST).
  This script always POSTs; GET with a long query gets truncated or 400s.
* Every mirror is an independent server with its own coverage and health.
  A broken mirror usually answers 200 with an HTML page containing
  "runtime error" or "Your queries are permanently banned" -- treat the body,
  not the status code, as the truth.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import time
import urllib.parse
import urllib.request

UA = "fifi-hermes-osm-overpass/1.0 (local agent; contact: vinny)"

# Order matters: biggest coverage first, then independent mirrors.
ENDPOINTS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass.osm.ch/api/interpreter",  # Switzerland only
]

BAD_BODY_MARKERS = (
    "runtime error",
    "permanently banned",
    "Query timed out",
    "rate_limited",
    "Dispatcher_Client::request_read_and_idx",
    "<!DOCTYPE html",
)


def _post(endpoint: str, ql: str, timeout: int) -> dict:
    body = urllib.parse.urlencode({"data": ql}).encode()
    req = urllib.request.Request(
        endpoint, data=body, headers={"User-Agent": UA, "Accept": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read().decode("utf-8", "replace")
    stripped = raw.lstrip()
    if stripped.startswith("<") or any(m in raw for m in BAD_BODY_MARKERS):
        raise RuntimeError("mirror returned an error page: " + " ".join(raw.split())[:200])
    return json.loads(raw)


def run(ql: str, timeout: int, endpoint: str | None) -> tuple[dict, str]:
    tried = [endpoint] if endpoint else list(ENDPOINTS)
    errors = []
    for url in tried:
        try:
            return _post(url, ql, timeout), url
        except Exception as exc:  # noqa: BLE001 - failover wants every error
            errors.append(f"  {url}\n    {type(exc).__name__}: {exc}")
    raise SystemExit("all Overpass mirrors failed:\n" + "\n".join(errors))


def status(timeout: int = 15) -> None:
    for url in ENDPOINTS:
        started = time.time()
        try:
            data = _post(url, '[out:json][timeout:10];node["amenity"="cafe"](47.377,8.53,47.379,8.535);out 1;',
                         timeout)
            n = len(data.get("elements", []))
            print(f"OK    {url}  {n} element(s)  {time.time() - started:.1f}s")
        except Exception as exc:  # noqa: BLE001
            print(f"FAIL  {url}  {type(exc).__name__}: {' '.join(str(exc).split())[:120]}")


def build_bbox_query(bbox: str, tags: list[str], limit: int, timeout: int) -> str:
    parts = bbox.split(",")
    if len(parts) != 4:
        raise SystemExit("--bbox wants south,west,north,east (4 numbers)")
    # Every --tag is ANDed onto the same selector: nwr["a"="1"]["b"](bbox).
    selector = ""
    for tag in tags:
        if "=" in tag:
            key, value = tag.split("=", 1)
            selector += f'["{key}"="{value}"]'
        else:  # bare key = existence filter, e.g. --tag name
            selector += f'["{tag}"]'
    if not selector:
        raise SystemExit("--bbox needs at least one --tag")
    return f"[out:json][timeout:{timeout}];nwr{selector}({bbox});out center tags {limit};"


def rows_from(data: dict) -> list[dict]:
    rows = []
    for el in data.get("elements", []):
        lat = el.get("lat") or (el.get("center") or {}).get("lat")
        lon = el.get("lon") or (el.get("center") or {}).get("lon")
        row = {
            "type": el.get("type", ""),
            "id": el.get("id", ""),
            "lat": lat,
            "lon": lon,
            "name": (el.get("tags") or {}).get("name", ""),
        }
        for k, v in (el.get("tags") or {}).items():
            if k not in ("name",):
                row[k] = v
        rows.append(row)
    return rows


def main() -> None:
    ap = argparse.ArgumentParser(description="Query the Overpass API with mirror failover.")
    ap.add_argument("--query", "-q", help="Overpass QL string")
    ap.add_argument("--file", "-f", help="file containing Overpass QL")
    ap.add_argument("--bbox", help="south,west,north,east (shortcut mode)")
    ap.add_argument("--tag", action="append", default=[], help="key=value filter (shortcut mode, repeatable)")
    ap.add_argument("--limit", type=int, default=100, help="max elements (shortcut mode)")
    ap.add_argument("--format", choices=["json", "csv", "geojson", "count"], default="json")
    ap.add_argument("--timeout", type=int, default=90, help="HTTP + query timeout seconds")
    ap.add_argument("--endpoint", help="pin one mirror URL")
    ap.add_argument("--status", action="store_true", help="probe every mirror and exit")
    args = ap.parse_args()

    if args.status:
        status(args.timeout)
        return

    if args.file:
        with open(args.file, encoding="utf-8") as fh:
            ql = fh.read()
    elif args.query:
        ql = args.query
    elif args.bbox:
        ql = build_bbox_query(args.bbox, args.tag, args.limit, args.timeout)
    else:
        ap.error("need --query, --file, --bbox or --status")

    data, url = run(ql, args.timeout, args.endpoint)
    elements = data.get("elements", [])
    print(f"# {len(elements)} element(s) from {url}", file=sys.stderr)

    if args.format == "json":
        json.dump(data, sys.stdout, indent=1, ensure_ascii=False)
        print()
    elif args.format == "count":
        print(len(elements))
    elif args.format == "csv":
        rows = rows_from(data)
        cols = ["type", "id", "lat", "lon", "name"]
        extra = sorted({k for r in rows for k in r if k not in cols})
        writer = csv.DictWriter(sys.stdout, fieldnames=cols + extra, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    else:  # geojson
        feats = []
        for r in rows_from(data):
            if r["lat"] is None:
                continue
            feats.append({
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [r["lon"], r["lat"]]},
                "properties": {k: v for k, v in r.items() if k not in ("lat", "lon")},
            })
        json.dump({"type": "FeatureCollection", "features": feats}, sys.stdout, indent=1, ensure_ascii=False)
        print()


if __name__ == "__main__":
    main()
