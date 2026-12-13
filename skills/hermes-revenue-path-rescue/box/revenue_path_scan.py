"""Revenue path scan: one business booking/contact path, desktop pass + mobile pass.

Never fills an input, never submits a form, never clicks inside a booking widget,
never clicks anything matching pay/checkout/confirm/submit/buy/purchase/donate,
never completes a booking or payment.

A row is written only after its evidence files exist on disk.
"""
import json
import os
import re
import time
from datetime import datetime, timezone

from playwright.sync_api import sync_playwright

DESKTOP_UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
MOBILE_UA = ("Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) "
             "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1")

DESKTOP_CAP = 25.0
MOBILE_CAP = 20.0
SETTLE_MIN = 5.0
FULLPAGE_LIMIT = 5.0

DEFECT_CODES = ["PATH_HTTP_ERROR", "WIDGET_NOT_RENDERED", "REQUIRED_REQUEST_FAILED",
                "FORM_NOT_FOUND", "BAD_TEL_LINK"]

CLICK_RX = re.compile(r"\b(book|book now|book online|book an appointment)\b", re.I)

FORM_JS = """
() => {
  const vis = (el) => {
    const r = el.getBoundingClientRect();
    const s = getComputedStyle(el);
    return r.width > 2 && r.height > 2 && s.visibility !== 'hidden' && s.display !== 'none' && s.opacity !== '0';
  };
  const forms = Array.from(document.querySelectorAll('form')).filter(f =>
    vis(f) &&
    f.querySelector('input[type=email],input[type=tel],input[type=text],textarea') &&
    f.querySelector('button,[type=submit],input[type=submit]'));
  const tel = Array.from(document.querySelectorAll('a[href^="tel:"]')).map(a => a.getAttribute('href'));
  return {forms: forms.length, tel: tel, title: document.title || ''};
}
"""


def now_iso():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def load_platforms(path):
    """Only entries marked verified:true are used. The rest are inert."""
    with open(path, "r", encoding="utf-8") as fh:
        data = json.load(fh)
    out = {}
    for key, entry in data.get("platforms", {}).items():
        if entry.get("verified") is True:
            out[key] = entry
    return out


def platform_for(url, platforms):
    host = re.sub(r"^www\.", "", (url or "").lower())
    for key, entry in platforms.items():
        for pat in entry.get("host_patterns", []):
            if pat.lower() in host:
                return key
    return None


def host_matches(url, platforms):
    host = ""
    try:
        from urllib.parse import urlparse
        host = (urlparse(url).hostname or "").lower()
    except Exception:
        return False
    for entry in platforms.values():
        for pat in entry.get("host_patterns", []):
            if pat.lower() in host:
                return True
    return False


def tel_is_dialable(href):
    digits = re.sub(r"\D", "", href[4:] if href.lower().startswith("tel:") else href)
    if len(digits) == 11 and digits.startswith("1"):
        return True
    if len(digits) == 10 and digits[0] in "23456789":
        return True
    return False


def _screenshot(page, path, full=False):
    try:
        if full:
            page.screenshot(path=path, full_page=True, timeout=int(FULLPAGE_LIMIT * 1000))
        else:
            page.screenshot(path=path, timeout=int(FULLPAGE_LIMIT * 1000))
        return os.path.exists(path) and os.path.getsize(path) > 0
    except Exception:
        return False


def _one_pass(browser, row, pass_name, cap, platforms, evidence_dir):
    mobile = pass_name == "mobile"
    started = time.time()
    net = {"status": None, "final_url": None, "requests": 0, "failed_requests": [],
           "platform_failures": [], "console_errors": [], "page_errors": [],
           "elapsed": None, "error": None}
    dom = {"widget_count": 0, "form_count": None, "tel_links": [], "tel_bad": [],
           "title": "", "click_attempt": None, "error": None}

    shot = os.path.join(evidence_dir, "%s.png" % pass_name)
    shot_full = os.path.join(evidence_dir, "%s_full.png" % pass_name)

    context = browser.new_context(
        user_agent=MOBILE_UA if mobile else DESKTOP_UA,
        viewport={"width": 390, "height": 844} if mobile else {"width": 1280, "height": 800},
        is_mobile=mobile,
        has_touch=mobile,
        device_scale_factor=2 if mobile else 1,
    )
    page = context.new_page()

    def on_console(msg):
        try:
            if msg.type == "error":
                net["console_errors"].append({"text": msg.text[:500]})
        except Exception:
            pass

    def on_pageerror(err):
        net["page_errors"].append({"text": str(err)[:500]})

    def on_requestfailed(req):
        try:
            failure = req.failure or ""
            rec = {"url": req.url, "type": req.resource_type, "status": None, "failure": failure}
            net["failed_requests"].append(rec)
            if host_matches(req.url, platforms):
                net["platform_failures"].append(rec)
        except Exception:
            pass

    def on_response(resp):
        try:
            if resp.status >= 400:
                rec = {"url": resp.url, "type": resp.request.resource_type,
                       "status": resp.status, "failure": None}
                net["failed_requests"].append(rec)
                if host_matches(resp.url, platforms):
                    net["platform_failures"].append(rec)
        except Exception:
            pass

    page.on("console", on_console)
    page.on("pageerror", on_pageerror)
    page.on("requestfailed", on_requestfailed)
    page.on("response", on_response)

    try:
        remaining = cap - (time.time() - started)
        response = page.goto(row["revenue_path_url"], wait_until="load",
                             timeout=max(5.0, remaining) * 1000)
        if response is not None:
            net["status"] = response.status
        net["final_url"] = page.url

        settle = min(SETTLE_MIN, max(0.0, cap - (time.time() - started) - 2))
        try:
            page.wait_for_load_state("networkidle", timeout=int(settle * 1000))
        except Exception:
            pass

        # widget count, verified selectors only, non-zero rendered size
        widget_selectors = []
        detected = platform_for(row["revenue_path_url"], platforms)
        for key in ([detected] if detected else list(platforms)):
            if key and key in platforms:
                widget_selectors.extend(platforms[key].get("widget_selectors", []))
        widget_selectors = list(dict.fromkeys(widget_selectors))

        def count_widgets():
            total = 0
            for sel in widget_selectors:
                try:
                    for handle in page.query_selector_all(sel):
                        box = handle.bounding_box()
                        if box and box.get("width", 0) > 2 and box.get("height", 0) > 2:
                            total += 1
                except Exception:
                    continue
            return total

        dom["widget_count"] = count_widgets()

        # one allowed click when a widget is expected and nothing rendered
        if row.get("expected") == "widget" and dom["widget_count"] == 0:
            try:
                click_deadline = min(time.time() + 8.0, started + cap - 2)
                candidate = None
                for el in page.query_selector_all("a,button"):
                    try:
                        text = (el.inner_text() or "").strip()
                        box = el.bounding_box()
                        if text and box and CLICK_RX.search(text) and box.get("width", 0) > 2:
                            candidate = el
                            break
                    except Exception:
                        continue
                if candidate is not None:
                    candidate.click(timeout=max(1500, int((click_deadline - time.time()) * 1000)))
                    dom["click_attempt"] = "clicked Book control"
                    try:
                        page.wait_for_load_state("networkidle",
                                                 timeout=max(1000, int((click_deadline - time.time()) * 1000)))
                    except Exception:
                        pass
                    time.sleep(1.0)
                    dom["widget_count"] = count_widgets()
                else:
                    dom["click_attempt"] = "no visible Book control found"
            except Exception as exc:
                dom["click_attempt"] = "click failed: %s" % str(exc)[:200]

        info = page.evaluate(FORM_JS)
        dom["form_count"] = int(info.get("forms") or 0)
        dom["tel_links"] = info.get("tel") or []
        dom["title"] = info.get("title") or ""
        dom["tel_bad"] = [t for t in dom["tel_links"] if not tel_is_dialable(t)]

        _screenshot(page, shot, full=False)
        _screenshot(page, shot_full, full=True)
    except Exception as exc:
        msg = str(exc)[:400]
        net["error"] = msg
        dom["error"] = msg
        try:
            _screenshot(page, shot, full=False)
        except Exception:
            pass
    finally:
        net["elapsed"] = round(time.time() - started, 2)
        try:
            context.close()
        except Exception:
            pass

    return net, dom, shot, shot_full


def classify(row, net, dom):
    """Return (codes, detail). A code needs the measured evidence behind it."""
    codes = []
    detail = {}
    if net.get("error"):
        return [], {"error": net["error"]}

    status = net.get("status")
    page_missing = False
    if status is not None and status >= 400:
        page_missing = True
        detail["PATH_HTTP_ERROR"] = "status %s" % status
    elif "404" in (dom.get("title") or "").lower() or "page not found" in (dom.get("title") or "").lower():
        page_missing = True
        detail["PATH_HTTP_ERROR"] = "title %r" % dom.get("title")
    if page_missing:
        # the document itself is an error page; nothing measured inside it is a
        # separate finding, and printing two codes for one failed page would
        # overstate what was observed
        codes.append("PATH_HTTP_ERROR")
        return codes, detail

    if net.get("platform_failures"):
        first = net["platform_failures"][0]
        codes.append("REQUIRED_REQUEST_FAILED")
        detail["REQUIRED_REQUEST_FAILED"] = "%s %s" % (
            first.get("status") or first.get("failure") or "failed", first.get("url"))

    if row.get("expected") == "widget" and dom.get("form_count") is not None and dom.get("widget_count") == 0:
        codes.append("WIDGET_NOT_RENDERED")
        detail["WIDGET_NOT_RENDERED"] = "0 rendered widgets (%s)" % dom.get("click_attempt")

    if row.get("expected") == "form" and dom.get("form_count") == 0:
        codes.append("FORM_NOT_FOUND")
        detail["FORM_NOT_FOUND"] = "0 visible forms"

    if dom.get("tel_bad"):
        codes.append("BAD_TEL_LINK")
        detail["BAD_TEL_LINK"] = ", ".join(dom["tel_bad"][:3])

    return list(dict.fromkeys(codes)), detail


def scan_path(browser, row, platforms, evidence_dir):
    """Scan one revenue path. Returns a partial results row (without input columns)."""
    os.makedirs(evidence_dir, exist_ok=True)
    started = time.time()
    passes = {}
    net_all = {"measured_url": row["revenue_path_url"], "passes": {}}
    dom_all = {"passes": {}}
    shots = {}
    errors = 0

    for pass_name, cap in (("desktop", DESKTOP_CAP), ("mobile", MOBILE_CAP)):
        net, dom, shot, shot_full = _one_pass(browser, row, pass_name, cap, platforms, evidence_dir)
        passes[pass_name] = (net, dom)
        net_all["passes"][pass_name] = net
        dom_all["passes"][pass_name] = dom
        shots[pass_name] = shot
        if net.get("error"):
            errors += 1

    if errors == 2:
        result = {
            "qualified": False,
            "defect_codes": "SCAN_FAILED",
            "severity": "",
            "measured_at": now_iso(),
            "notes": "both passes failed: %s" % (
                passes["desktop"][0].get("error") or passes["mobile"][0].get("error")),
        }
    else:
        per_pass = {}
        for name, (net, dom) in passes.items():
            if net.get("error"):
                continue
            codes, detail = classify(row, net, dom)
            per_pass[name] = (codes, detail)

        all_codes = {c for codes, _ in per_pass.values() for c in codes}
        both = set.intersection(*[set(c) for c, _ in per_pass.values()]) if per_pass else set()
        codes = [c for c in DEFECT_CODES if c in all_codes]

        notes = []
        for name, (net, dom) in passes.items():
            notes.append("%s: status=%s elapsed=%ss widgets=%s forms=%s tel=%s%s" % (
                name, net.get("status"), net.get("elapsed"), dom.get("widget_count"),
                dom.get("form_count"), len(dom.get("tel_links") or []),
                (" click=%s" % dom.get("click_attempt")) if dom.get("click_attempt") else "",
            ))
        for name, (codes_p, detail_p) in per_pass.items():
            for c, v in detail_p.items():
                notes.append("%s %s: %s" % (name, c, v))
        for name, (net, dom) in passes.items():
            if net.get("error"):
                notes.append("%s error: %s" % (name, net["error"]))

        result = {
            "qualified": bool(codes),
            "defect_codes": "; ".join(codes),
            "severity": ("high" if codes and set(codes) <= both else "medium") if codes else "",
            "measured_at": now_iso(),
            "notes": " | ".join(notes)[:1500],
        }

    net_all["total_elapsed"] = round(time.time() - started, 2)
    with open(os.path.join(evidence_dir, "network.json"), "w", encoding="utf-8") as fh:
        json.dump(net_all, fh, indent=2)
    with open(os.path.join(evidence_dir, "dom.json"), "w", encoding="utf-8") as fh:
        json.dump(dom_all, fh, indent=2)

    # A row is written only if its evidence exists on disk.
    have_shots = any(os.path.exists(p) and os.path.getsize(p) > 0 for p in shots.values())
    if not have_shots:
        result["defect_codes"] = "SCAN_FAILED"
        result["qualified"] = False
        result["severity"] = ""
        result["notes"] = (result.get("notes", "") + " | no screenshot written").strip(" |")
    return result


def make_browser(playwright, chromium_path=None):
    exe = chromium_path or os.environ.get("RPR_CHROMIUM", "/usr/bin/chromium")
    kwargs = {"headless": True, "args": ["--no-sandbox", "--disable-dev-shm-usage"]}
    if exe and os.path.exists(exe):
        kwargs["executable_path"] = exe
    return playwright.chromium.launch(**kwargs)
