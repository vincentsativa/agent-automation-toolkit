"""Prospect collection (Overpass) and revenue-path enrichment, both run on the box.

collect : one metro + one category -> prospects_raw.csv (+ prospects_no_site.csv)
enrich  : prospects_raw.csv -> prospects.csv (the scan input) + funnel counts

No browser here: enrich reads the homepage over plain HTTP only.
"""
import argparse
import csv
import json
import os
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from urllib.parse import urljoin, urlparse

import requests

HERE = os.path.dirname(os.path.abspath(__file__))
CONFIG = os.path.join(HERE, "..", "config")

DESKTOP_UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")

RAW_ORDER = ["osm_id", "osm_type", "business_name", "phone", "email", "website",
             "contact_website", "address", "lat", "lon", "category",
             "osm_check_date", "collected_at"]

PATH_ORDER = ["business_name", "website", "revenue_path_url", "platform", "contact",
              "expected", "cms", "contact_source", "slug", "osm_id"]

# word boundaries matter: "playbook", "facebook" and "notebook" are not booking paths
BOOK_RX = re.compile(r"(?<![a-z])(book|booking|book-now|booknow|schedule|appointment|reserve)(?![a-z])", re.I)
CONTACT_RX = re.compile(r"(?<![a-z])contact(?![a-z])", re.I)


def url_tokens(url):
    from urllib.parse import urlparse
    parts = urlparse(url)
    return re.split(r"[^a-z0-9]+", (parts.path + " " + parts.query).lower())


def book_url(url):
    return any(tok in ("book", "booking", "booknow", "book-now", "schedule",
                       "appointment", "appointments", "reserve") for tok in url_tokens(url))


def contact_url(url):
    return "contact" in url_tokens(url)
EMAIL_RX = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
STRICT_EMAIL_RX = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}$")
ASSET_SUFFIXES = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".js", ".css")


def clean_email(value):
    """One usable address, or an empty string.

    Scraped values arrive as semicolon or comma lists, with JSON backslash
    escapes, angle brackets and trailing punctuation. None of that is an
    address, and none of it may reach a packet or an SMTP envelope."""
    if not value:
        return ""
    for chunk in re.split(r"[;,\s]+", value.replace("\\", " ")):
        cand = chunk.strip().strip("<>()[]\"'").rstrip(".")
        if not cand or not STRICT_EMAIL_RX.match(cand):
            continue
        if cand.lower().endswith(ASSET_SUFFIXES):
            continue
        return cand
    return ""


def now_iso():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def load_json(name):
    with open(os.path.join(CONFIG, name), "r", encoding="utf-8") as fh:
        return json.load(fh)


def registered_domain(url):
    try:
        host = (urlparse(url if "//" in url else "http://" + url).hostname or "").lower()
    except Exception:
        return ""
    host = re.sub(r"^www\.", "", host)
    parts = [p for p in host.split(".") if p]
    if len(parts) >= 2:
        return ".".join(parts[-2:])
    return host


def categories():
    out = {}
    with open(os.path.join(CONFIG, "categories.csv"), newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            out[row["name"]] = row
    return out


def overpass_query(bbox, key, value, tag):
    s, w, n, e = bbox
    return ('[out:json][timeout:90];\n'
            'nwr["%s"="%s"]["%s"](%s,%s,%s,%s);\n'
            'out center tags 2000;' % (key, value, tag, s, w, n, e))


def overpass_fetch(mirrors, body):
    """One attempt per mirror, in order. A runtime error moves to the next mirror."""
    last = None
    for url in mirrors:
        try:
            resp = requests.post(url, data={"data": body},
                                 headers={"User-Agent": "revenue-path-rescue/1.0 (contact hello@phantom-byte.com)"},
                                 timeout=95)
            text = resp.text or ""
            if resp.status_code != 200 or "runtime error" in text.lower() or "query timed out" in text.lower():
                last = "mirror %s status=%s body=%s" % (url, resp.status_code, text[:200])
                continue
            data = resp.json()
            return data.get("elements", []), url
        except Exception as exc:
            last = "mirror %s failed: %s" % (url, exc)
            continue
    raise RuntimeError("every Overpass mirror failed: %s" % last)


def collect(args):
    query = load_json("query.json")
    cats = categories()
    if args.category not in cats:
        raise SystemExit("unknown category %r; config/categories.csv has %s" % (args.category, ", ".join(cats)))
    if args.metro not in query["metros"]:
        raise SystemExit("unknown metro %r; config/query.json has %s" % (args.metro, ", ".join(query["metros"])))
    bbox = query["metros"][args.metro]
    cat = cats[args.category]
    mirrors = query["overpass_mirrors"]
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    elements = []
    for tag in ("website", "contact:website"):
        body = overpass_query(bbox, cat["osm_key"], cat["osm_value"], tag)
        found, used = overpass_fetch(mirrors, body)
        if not found:
            # a zero result is re-run once on the other mirror before it is believed
            other = [m for m in mirrors if m != used] or mirrors
            found, _ = overpass_fetch(other, body)
        print("collect: %s -> %d elements (%s)" % (tag, len(found), used), flush=True)
        elements.extend(found)

    by_id = {}
    for el in elements:
        tags = el.get("tags") or {}
        key = (el.get("type"), el.get("id"))
        if key not in by_id:
            by_id[key] = el

    rows = []
    no_site = []
    seen = {}
    for el in by_id.values():
        tags = el.get("tags") or {}
        name = tags.get("name") or ""
        if not name:
            continue
        website = (tags.get("website") or "").strip()
        contact_website = (tags.get("contact:website") or "").strip()
        site = website or contact_website
        center = el.get("center") or {}
        lat = center.get("lat") or el.get("lat") or ""
        lon = center.get("lon") or el.get("lon") or ""
        row = {
            "osm_id": el.get("id"),
            "osm_type": el.get("type"),
            "business_name": name,
            "phone": (tags.get("phone") or tags.get("contact:phone") or "").strip(),
            "email": (tags.get("email") or tags.get("contact:email") or "").strip(),
            "website": website,
            "contact_website": contact_website,
            "address": " ".join(x for x in [tags.get("addr:housenumber"), tags.get("addr:street"),
                                           tags.get("addr:city"), tags.get("addr:postcode")] if x),
            "lat": lat, "lon": lon, "category": args.category,
            "osm_check_date": today, "collected_at": now_iso(),
        }
        if not site:
            no_site.append(row)
            continue
        dom = registered_domain(site)
        if dom and dom in seen:
            continue
        if dom:
            seen[dom] = True
        rows.append(row)

    out = args.out
    os.makedirs(os.path.dirname(os.path.abspath(out)) or ".", exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=RAW_ORDER)
        writer.writeheader()
        writer.writerows(rows)
    no_site_path = os.path.join(os.path.dirname(os.path.abspath(out)), "prospects_no_site.csv")
    with open(no_site_path, "w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=RAW_ORDER)
        writer.writeheader()
        writer.writerows(no_site)
    print("collect: %d with a website, %d with no website -> %s" % (len(rows), len(no_site), out), flush=True)
    return 0


def detect_cms(html):
    low = html.lower()
    if "/wp-content/" in low or "/wp-includes/" in low:
        return "wordpress"
    if 'name="generator" content="wordpress' in low:
        return "wordpress"
    return "other"


def detect_platform(html, platforms):
    low = html.lower()
    for key, entry in platforms.items():
        for pat in entry.get("host_patterns", []):
            if pat.lower() in low:
                return key
    return ""


def extract_links(html, base_url):
    links = []
    for m in re.finditer(r'<a\b[^>]*?href\s*=\s*["\']([^"\']+)["\'][^>]*>(.*?)</a>', html, re.I | re.S):
        href, text = m.group(1).strip(), re.sub(r"<[^>]+>", " ", m.group(2))
        text = re.sub(r"\s+", " ", text).strip()
        if href.lower().startswith(("mailto:", "tel:", "javascript:", "#")):
            continue
        links.append((urljoin(base_url, href), text))
    return links


def find_path(html, base_url, platforms):
    """The revenue path, chosen the way a customer would reach it. A booking link
    is only expected to carry a widget when a verified platform is actually
    present; otherwise it is just a page and only page-level defects can fire."""
    links = extract_links(html, base_url)
    for url, text in links:
        if book_url(url) or BOOK_RX.search(text or ""):
            return url, "book"
    for url, text in links:
        if contact_url(url) or CONTACT_RX.search(text or ""):
            return url, "contact"
    if detect_platform(html, platforms):
        return base_url, "book"
    return "", "none"


def find_contact(html, osm_email):
    for m in re.finditer(r'mailto:([^"\'#\s]+)', html, re.I):
        cand = clean_email(m.group(1))
        if cand:
            return cand, "page-mailto"
    for raw in EMAIL_RX.findall(html):
        cand = clean_email(raw)
        if not cand:
            continue
        low = cand.lower()
        if "sentry" in low or "example.com" in low or "domain.com" in low:
            continue
        return cand, "page-text"
    cand = clean_email(osm_email)
    if cand:
        return cand, "osm-tag"
    return "", "none"


def slug_for(url):
    dom = registered_domain(url)
    return re.sub(r"[^a-z0-9]+", "-", dom).strip("-") or "unknown"


def enrich_one(row, platforms, timeout):
    out = {"business_name": row["business_name"], "website": row.get("website") or row.get("contact_website"),
           "revenue_path_url": "", "platform": "", "contact": "", "expected": "none",
           "cms": "", "contact_source": "none", "slug": "", "osm_id": row.get("osm_id", ""),
           "_state": ""}
    site = out["website"]
    out["slug"] = slug_for(site)
    headers = {"User-Agent": DESKTOP_UA, "Accept": "text/html,application/xhtml+xml"}
    try:
        resp = requests.get(site, headers=headers, timeout=timeout, allow_redirects=True)
    except Exception:
        out["_state"] = "site_unreachable"
        return out
    if resp.status_code >= 400 or not resp.text:
        out["_state"] = "site_unreachable"
        return out
    html = resp.text
    base = resp.url or site
    out["cms"] = detect_cms(html)
    out["platform"] = detect_platform(html, platforms)
    path_url, path_kind = find_path(html, base, platforms)
    if not path_url:
        out["_state"] = "no_path"
        return out
    out["revenue_path_url"] = path_url
    try:
        pr = requests.get(path_url, headers=headers, timeout=timeout, allow_redirects=True)
        out["_path_status"] = pr.status_code
        path_html = pr.text or ""
    except Exception:
        out["_path_status"] = 0
        path_html = ""
    platform_on_path = detect_platform(path_html, platforms) or detect_platform(html, platforms)
    if platform_on_path:
        out["expected"] = "widget"
        out["platform"] = out["platform"] or platform_on_path
    elif path_kind == "contact":
        out["expected"] = "form"
    elif path_kind == "book":
        # a book/booking link with no verified platform in sight: the page can
        # still return an error or carry an undialable number, nothing more
        out["expected"] = "none" if not re.search(r"<form", path_html, re.I) else "form"
    else:
        out["expected"] = "none"
    contact, source = find_contact(html, row.get("email") or "")
    if not contact and path_html:
        contact, source = find_contact(path_html, row.get("email") or "")
    out["contact"], out["contact_source"] = contact, source
    out["_state"] = "ok"
    return out


def enrich(args):
    platforms_all = load_json("platforms.json")["platforms"]
    platforms = {k: v for k, v in platforms_all.items() if v.get("verified") is True}
    rows = []
    with open(args.raw, newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))

    results = []
    lock = threading.Lock()

    def work(row):
        res = enrich_one(row, platforms, args.timeout)
        with lock:
            results.append(res)
        return res

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        list(pool.map(work, rows))

    keep = [r for r in results if r["revenue_path_url"]]
    out_path = args.out
    os.makedirs(os.path.dirname(os.path.abspath(out_path)) or ".", exist_ok=True)
    with open(out_path, "w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=PATH_ORDER)
        writer.writeheader()
        for r in keep:
            writer.writerow({k: r.get(k, "") for k in PATH_ORDER})

    reachable = sum(1 for r in results if r["_state"] != "site_unreachable")
    with_contact = sum(1 for r in keep if r["contact"])
    counts = {
        "raw_rows": len(rows),
        "with_a_website": len(rows),
        "reachable": reachable,
        "with_a_path": len(keep),
        "with_a_contact": with_contact,
        "no_path": sum(1 for r in results if r["_state"] == "no_path"),
        "unreachable": sum(1 for r in results if r["_state"] == "site_unreachable"),
        "platform_verified": sorted(platforms.keys()),
    }
    counts_path = os.path.join(os.path.dirname(os.path.abspath(out_path)), "funnel.json")
    with open(counts_path, "w", encoding="utf-8") as fh:
        json.dump(counts, fh, indent=2)
    print("funnel: " + json.dumps(counts), flush=True)
    if not platforms:
        print("WARNING: no platform is marked verified in config/platforms.json, so no page can "
              "expect a widget and WIDGET_NOT_RENDERED/REQUIRED_REQUEST_FAILED cannot fire. "
              "Enrich still finds book/contact paths; contact forms and tel links still qualify.",
              flush=True)
    return 0


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("collect")
    c.add_argument("--metro", default=None)
    c.add_argument("--category", default=None)
    c.add_argument("--out", default="prospects_raw.csv")
    cc = sub.add_parser("enrich")
    cc.add_argument("--raw", default="prospects_raw.csv")
    cc.add_argument("--out", default="prospects.csv")
    cc.add_argument("--workers", type=int, default=8)
    cc.add_argument("--timeout", type=float, default=15.0)
    pth = sub.add_parser("path")
    pth.add_argument("--url", required=True)
    pth.add_argument("--name", default="Requested site")
    pth.add_argument("--timeout", type=float, default=15.0)
    args = ap.parse_args()
    if args.cmd == "path":
        platforms_all = load_json("platforms.json")["platforms"]
        platforms = {k: v for k, v in platforms_all.items() if v.get("verified") is True}
        url = args.url.strip()
        if not url.lower().startswith(("http://", "https://")):
            url = "http://" + url
        row = enrich_one({"business_name": args.name, "website": url, "email": ""},
                         platforms, args.timeout)
        print(json.dumps({k: row.get(k, "") for k in PATH_ORDER}))
        return 0
    if args.cmd == "collect":
        query = load_json("query.json")
        args.metro = args.metro or query.get("default_metro")
        if not args.category:
            raise SystemExit("--category is required (see config/categories.csv)")
        return collect(args)
    return enrich(args)


if __name__ == "__main__":
    raise SystemExit(main())
