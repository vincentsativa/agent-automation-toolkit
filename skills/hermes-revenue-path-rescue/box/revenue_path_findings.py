"""Findings sheet renderer. One page, US Letter, Chromium PDF.

Print rule, enforced here and nowhere else:
  a code is printed only when it is on the row, AND its evidence_required field
  is present in the named evidence file, AND the screenshot for the pass that
  carries the code exists and is not empty.
If any code on a row fails that rule, no sheet is written for the row and the
row is logged as SHEET_BLOCKED with the missing item. Nothing is invented.
"""
import argparse
import csv
import json
import os
import re
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATE = os.path.join(HERE, "templates", "findings_sheet.html")
EASTERN = ZoneInfo("America/New_York")


def load_json(path):
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def field_present(obj, dotted):
    cur = obj
    for part in dotted.split("."):
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        else:
            return False
    if cur is None:
        return False
    if isinstance(cur, (list, dict, str)):
        return len(cur) > 0
    if isinstance(cur, (int, float)):
        return True  # zero is a measured value, and for these fields it is the finding
    return bool(cur)


def passes_carrying(code, net, dom):
    hits = []
    for name, rec in (net.get("passes") or {}).items():
        d = (dom.get("passes") or {}).get(name) or {}
        if code == "PATH_HTTP_ERROR":
            if (rec.get("status") or 0) >= 400:
                hits.append(name)
        elif code == "WIDGET_NOT_RENDERED":
            if d.get("widget_count") == 0 and d.get("form_count") is not None:
                hits.append(name)
        elif code == "REQUIRED_REQUEST_FAILED":
            if rec.get("platform_failures"):
                hits.append(name)
        elif code == "FORM_NOT_FOUND":
            if d.get("form_count") == 0:
                hits.append(name)
        elif code == "BAD_TEL_LINK":
            if d.get("tel_bad"):
                hits.append(name)
    return hits


def measured_value(code, net, dom, passes):
    if not passes:
        return ""
    p = passes[0]
    rec = (net.get("passes") or {}).get(p) or {}
    d = (dom.get("passes") or {}).get(p) or {}
    if code == "PATH_HTTP_ERROR":
        return "HTTP %s on %s (%s)" % (rec.get("status"), rec.get("final_url") or "", p)
    if code == "WIDGET_NOT_RENDERED":
        return "0 booking widgets rendered after the Book control was tapped (%s)" % p
    if code == "REQUIRED_REQUEST_FAILED":
        f = (rec.get("platform_failures") or [{}])[0]
        return "%s on %s (%s)" % (f.get("status") or f.get("failure") or "request failed", f.get("url"), p)
    if code == "FORM_NOT_FOUND":
        return "0 forms with an input and a submit control on the page (%s)" % p
    if code == "BAD_TEL_LINK":
        return "tel:%s (%s)" % (", tel:".join(d.get("tel_bad") or []), p)
    return ""


def build_html(row, net, dom, defect_table, offer, shot_map):
    codes = [c.strip() for c in (row["defect_codes"] or "").split(";") if c.strip()]
    failures, fixes, shots = [], [], []
    for code in codes:
        entry = defect_table["codes"].get(code) or {}
        passes = passes_carrying(code, net, dom)
        failures.append('<div class="fail"><b>%s</b> &mdash; %s<div class="measured">Measured: %s</div></div>'
                        % (code, entry.get("test") or "", measured_value(code, net, dom, passes)))
        fixes.append("<p><b>%s.</b> %s</p>" % (code, entry.get("proposed_fix") or ""))
        for p in passes:
            path = shot_map.get((p, code))
            if path:
                shots.append('<div class="shot"><img src="file://%s" alt="%s view"><span>%s view</span></div>'
                             % (path.replace("\\", "/"), p, p))
    shots = list(dict.fromkeys(shots))
    if not shots:
        shots = ['<div class="shot"><span>No screenshot available for the recorded pass.</span></div>']

    measured_at = row["measured_at"]
    try:
        dt = datetime.fromisoformat(measured_at.replace("Z", "+00:00"))
        measured_et = dt.astimezone(EASTERN).strftime("%Y-%m-%d %H:%M %Z")
    except Exception:
        measured_et = measured_at

    html = open(TEMPLATE, "r", encoding="utf-8").read()
    return (html
            .replace("{{business}}", row["business_name"])
            .replace("{{tested_url}}", row["revenue_path_url"])
            .replace("{{measured_at_et}}", measured_et)
            .replace("{{failures_html}}", "\n".join(failures))
            .replace("{{fixes_html}}", "\n".join(fixes))
            .replace("{{screenshots_html}}", "\n".join(shots))
            .replace("{{price}}", str(offer["repair_price"]))
            .replace("{{retest}}", offer.get("retest_promise", "").replace("${price}", "$%s" % offer["repair_price"]))
            .replace("{{change_sheet_note}}", offer.get("change_sheet_note", "")))


def check_row(row, defect_table, evidence_dir, net, dom):
    """Return (ok, missing) for the print rule."""
    codes = [c.strip() for c in (row["defect_codes"] or "").split(";") if c.strip()]
    missing = []
    for code in codes:
        entry = defect_table["codes"].get(code) or {}
        req = entry.get("evidence_required") or {}
        fname, dotted = req.get("file"), req.get("field") or ""
        if fname in (None, "none"):
            missing.append("%s has no evidence_required" % code)
            continue
        payload = net if fname == "network.json" else dom
        pass_name = (passes_carrying(code, net, dom) or [None])[0]
        if pass_name is None:
            missing.append("%s: no pass carries this code" % code)
            continue
        real_field = dotted.replace("<pass>", pass_name)
        if not field_present(payload, real_field):
            missing.append("%s: %s missing in %s" % (code, real_field, fname))
        shot = os.path.join(evidence_dir, "%s.png" % pass_name)
        if not (os.path.exists(shot) and os.path.getsize(shot) > 0):
            missing.append("%s: screenshot evidence/<slug>/%s.png missing" % (code, pass_name))
    return (not missing), missing


def pdf_page_count(path):
    """Chromium writes one /Type /Page object per page. Counting them is a real
    read of the file that was written, not an estimate."""
    try:
        data = open(path, "rb").read()
    except Exception:
        return 0
    return len(re.findall(rb"/Type\s*/Page[^s]", data))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--config", default=os.path.join(HERE, "..", "config"))
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--max-tested", type=float, default=965.0,
                    help="content height in CSS px that still fits one Letter page "
                         "(one Letter page at 96dpi is 958px high with these margins)")
    args = ap.parse_args()

    defect_table = load_json(os.path.join(args.config, "defect_table.json"))
    offer = load_json(os.path.join(args.config, "offer.json"))
    results_path = os.path.join(args.run_dir, "results.csv")
    sheets_dir = os.path.join(args.run_dir, "sheets")
    os.makedirs(sheets_dir, exist_ok=True)
    blocked_log = os.path.join(sheets_dir, "SHEET_BLOCKED.log")

    rows = []
    with open(results_path, newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            if (row.get("qualified") or "").lower() in ("true", "1", "yes"):
                rows.append(row)
    if args.limit:
        rows = rows[:args.limit]
    if not rows:
        print("no qualified rows; nothing to render", flush=True)
        return 0

    from playwright.sync_api import sync_playwright

    written = 0
    with sync_playwright() as pw:
        browser = __import__("revenue_path_scan").make_browser(pw)
        for row in rows:
            slug = row["slug"]
            evidence_dir = os.path.join(args.run_dir, "evidence", slug)
            try:
                net = load_json(os.path.join(evidence_dir, "network.json"))
                dom = load_json(os.path.join(evidence_dir, "dom.json"))
            except Exception as exc:
                with open(blocked_log, "a", encoding="utf-8") as fh:
                    fh.write("%s\tSHEET_BLOCKED\tevidence unreadable: %s\n" % (slug, exc))
                continue
            ok, missing = check_row(row, defect_table, evidence_dir, net, dom)
            if not ok:
                with open(blocked_log, "a", encoding="utf-8") as fh:
                    fh.write("%s\tSHEET_BLOCKED\t%s\n" % (slug, "; ".join(missing)))
                print("SHEET_BLOCKED %s: %s" % (slug, "; ".join(missing)), flush=True)
                continue

            codes = [c.strip() for c in (row["defect_codes"] or "").split(";") if c.strip()]
            shot_map = {}
            for code in codes:
                for p in passes_carrying(code, net, dom):
                    shot_map[(p, code)] = os.path.join(evidence_dir, "%s.png" % p)

            html = build_html(row, net, dom, defect_table, offer, shot_map)
            tmp_html = os.path.join(sheets_dir, ".%s.html" % slug)
            with open(tmp_html, "w", encoding="utf-8") as fh:
                fh.write(html)
            page = browser.new_page(viewport={"width": 702, "height": 958})
            try:
                page.emulate_media(media="print")
                page.goto("file://" + tmp_html.replace("\\", "/"), wait_until="load")
                height = page.evaluate("() => Math.max(document.body.scrollHeight, document.documentElement.scrollHeight)")
                if height and height > args.max_tested:
                    with open(blocked_log, "a", encoding="utf-8") as fh:
                        fh.write("%s\tSHEET_BLOCKED\tcontent is %dpx, more than one page\n" % (slug, height))
                    print("SHEET_BLOCKED %s: content is %dpx, more than one page" % (slug, height), flush=True)
                    continue
                out_pdf = os.path.join(sheets_dir, "%s.pdf" % slug)
                page.pdf(path=out_pdf, format="Letter", print_background=True,
                         margin={"top": "14mm", "bottom": "12mm", "left": "14mm", "right": "14mm"})
                pages = pdf_page_count(out_pdf)
                if pages != 1:
                    with open(blocked_log, "a", encoding="utf-8") as fh:
                        fh.write("%s\tSHEET_BLOCKED\tpdf has %s pages, not one\n" % (slug, pages))
                    print("SHEET_BLOCKED %s: pdf has %s pages" % (slug, pages), flush=True)
                    try:
                        os.remove(out_pdf)
                    except Exception:
                        pass
                    continue
                if os.path.exists(out_pdf) and os.path.getsize(out_pdf) > 0:
                    written += 1
                    print("sheet %s (%d bytes)" % (out_pdf, os.path.getsize(out_pdf)), flush=True)
                else:
                    with open(blocked_log, "a", encoding="utf-8") as fh:
                        fh.write("%s\tSHEET_BLOCKED\tpdf not written\n" % slug)
            finally:
                page.close()
                try:
                    os.remove(tmp_html)
                except Exception:
                    pass
        browser.close()

    print("sheets written: %d of %d qualified rows" % (written, len(rows)), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
