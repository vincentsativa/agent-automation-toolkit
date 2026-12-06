#!/usr/bin/env python3
"""Count exact phrase hits in the Apify Store for each term given.

Usage: python3 store_probe.py "mcp security" "agent evaluation" ...
Pages the public store search API (100 per page) and counts items whose
title+description contains the term, because search is fuzzy.
"""
import json
import sys
import urllib.parse
import urllib.request

API = "https://api.apify.com/v2/store"
MAX_ITEMS = 300


def page(term, offset, limit=100):
    query = urllib.parse.urlencode(
        {"search": term, "limit": limit, "offset": offset}
    )
    req = urllib.request.Request(
        API + "?" + query, headers={"User-Agent": "Mozilla/5.0"}
    )
    with urllib.request.urlopen(req, timeout=40) as resp:
        return json.load(resp)["data"]


def probe(term, max_items=MAX_ITEMS):
    items = []
    offset = 0
    while len(items) < max_items:
        try:
            batch = page(term, offset)["items"]
        except Exception as exc:  # network or shape change
            print("ERR %r %s" % (term, exc), file=sys.stderr)
            break
        if not batch:
            break
        items.extend(batch)
        if len(batch) < 100:
            break
        offset += 100
    needle = term.lower()
    hits = [
        i
        for i in items
        if needle in (i.get("title", "") + " " + i.get("description", "")).lower()
    ]
    return items, hits


def verdict(n):
    if n == 0:
        return "OPEN"
    if n < 5:
        return "THIN"
    return "OCCUPIED"


for term in sys.argv[1:]:
    scanned, hits = probe(term)
    print(
        "%-28s scanned=%-4d exact_hits=%-3d %s"
        % (repr(term), len(scanned), len(hits), verdict(len(hits)))
    )
    for item in hits[:4]:
        print("    - %s | %s" % (item["title"][:70], item.get("username", "")))
