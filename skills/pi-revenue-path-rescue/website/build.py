"""Build the local mockup of phantom-byte.com/revenue-path-rescue.

The price is never typed into the page: it is read from config/offer.json and
substituted here, so the page, the findings sheet and the outreach email can
never disagree.
"""
import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL = HERE.parent
CONFIG = SKILL / "config"
OUT = HERE / "revenue-path-rescue.html"


def main():
    offer = json.loads((CONFIG / "offer.json").read_text(encoding="utf-8"))
    template = (HERE / "template.html").read_text(encoding="utf-8")
    price = offer["repair_price"]
    monitoring = offer["monitoring_price"]
    payment = offer.get("payment_link") or ""

    if payment:
        paid_block = ('<a class="cta alt" href="%s" target="_blank" rel="noopener">'
                      'Pay $%s and get started</a>' % (payment, price))
    else:
        paid_block = ('<a class="cta alt is-off" href="#start" aria-disabled="true" '
                      'title="Payment link not set yet">Pay $%s and get started</a>' % price)

    html = (template
            .replace("{{PRICE}}", str(price))
            .replace("{{MONITORING_PRICE}}", str(monitoring))
            .replace("{{PAID_BLOCK}}", paid_block)
            .replace("{{RETEST_PROMISE}}", offer.get("retest_promise", "").replace("${price}", "$%s" % price))
            .replace("{{CHANGE_SHEET_NOTE}}", offer.get("change_sheet_note", "")))
    leftover = re.findall(r"\{\{[A-Z_]+\}\}", html)
    if leftover:
        sys.exit("STOP: unfilled placeholders %s" % sorted(set(leftover)))
    digits = re.findall(r"\$\s?\d[\d,]*", html)
    ok = all(d.replace(" ", "").lstrip("$") in (str(price), str(monitoring)) for d in digits)
    if not ok:
        sys.exit("STOP: a typed price appears in the page that is not offer.json: %s" % digits)
    OUT.write_text(html, encoding="utf-8")
    print("wrote %s (%d bytes); prices from offer.json: %s / %s" % (OUT, len(html), price, monitoring))
    print("payment link: %s" % (payment or "NOT SET (button rendered inert until it is)"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
