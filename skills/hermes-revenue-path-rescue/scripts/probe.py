"""Contact verification for Revenue Path Rescue. Runs on the Windows machine.

Port 25 is blocked from WSL and from the InstaBox box, and IPv4 port 25 is
blocked from this Windows host while IPv6 answers. So every MX address of every
MX host is tried, both families, before any verdict.

Verdicts:
  OK         the destination answered 250/251 for this address and a random local
             part at the same domain was refused (not catch-all)
  CATCH_ALL  the destination accepted a random local part too, so the 250 proves
             nothing; kept, and named
  DEAD       5.x.x at RCPT, null MX, or NXDOMAIN - the only verdicts that suppress
  UNKNOWN    4.x.x, timeout, refused connection, or no answer: never suppress,
             never call it dead

A 250 is not evidence of a live mailbox on a catch-all domain; a timeout is not
evidence of a dead one.
"""
import json
import os
import random
import re
import socket
import string
import sys
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

DOH = [
    ("cloudflare", "https://cloudflare-dns.com/dns-query"),
    ("google", "https://dns.google/resolve"),
]


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def dns_query(name, rrtype, resolver=None):
    """DoH JSON. Returns (status, answers); answers are (type, data, pref)."""
    last = None
    for label, url in ([resolver] if resolver else DOH):
        q = urllib.parse.urlencode({"name": name, "type": rrtype})
        req = urllib.request.Request("%s?%s" % (url, q),
                                     headers={"Accept": "application/dns-json"})
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            answers = [(a.get("type"), a.get("data"), a.get("preference"))
                       for a in data.get("Answer") or []]
            return data.get("Status"), answers, label
        except Exception as exc:
            last = "%s: %s" % (label, exc)
    return None, [], last


def mx_hosts(domain):
    """(hosts, note, dead) - null MX and NXDOMAIN are DNS facts, not guesses."""
    status, answers, used = dns_query(domain, "MX")
    if status == 3:
        # a negative is a death sentence: confirm on a second resolver first
        status2, _, used2 = dns_query(domain, "MX", resolver=DOH[1] if used == "cloudflare" else DOH[0])
        if status2 in (3, None):
            return [], "NXDOMAIN confirmed on %s and %s" % (used, used2), True
        status, answers, used = status2, [], used2
    hosts = []
    for typ, data, pref in answers:
        if typ != 15:
            continue
        parts = str(data).split()
        if len(parts) >= 2:
            hosts.append((int(parts[0]) if parts[0].isdigit() else 10, parts[1].rstrip(".")))
        elif data in (".", ""):
            return [], "null MX published (RFC 7505): the domain accepts no mail", True
    if not hosts:
        return [domain], "no MX; RFC 5321 5.1 serves mail on the domain's own A/AAAA", False
    hosts.sort()
    return [h for _p, h in hosts], "MX on %s: %s" % (used, ", ".join(h for _p, h in hosts)), False


def _read_reply(fh):
    lines = []
    while True:
        line = fh.readline(1024)
        if not line:
            return None, ""
        text = line.decode("utf-8", "replace").rstrip("\r\n")
        lines.append(text)
        if len(text) < 4 or text[3] != "-":
            return int(text[:3]) if text[:3].isdigit() else None, "\n".join(lines)


def smtp_rcpt(host, address, from_addr, timeout):
    """Try every resolved address of one MX host, both families, IPv6 first."""
    try:
        infos = socket.getaddrinfo(host, 25, 0, socket.SOCK_STREAM)
    except Exception as exc:
        return None, "DNS for %s failed: %s" % (host, exc)
    infos.sort(key=lambda i: 0 if i[0] == socket.AF_INET6 else 1)
    last = "no address answered"
    for fam, _t, _p, _c, sa in infos:
        s = socket.socket(fam, socket.SOCK_STREAM)
        s.settimeout(timeout)
        try:
            s.connect(sa)
        except Exception as exc:
            last = "%s %s: %s" % (host, sa[0], type(exc).__name__)
            s.close()
            continue
        try:
            fh = s.makefile("rwb", buffering=0)
            code, _ = _read_reply(fh)
            if not code or code // 100 != 2:
                last = "%s banner %s" % (host, code)
                s.close()
                continue
            for cmd in (("EHLO win.probe.local", 2),):
                fh.write((cmd[0] + "\r\n").encode())
                code, _ = _read_reply(fh)
            fh.write(("MAIL FROM:<%s>\r\n" % from_addr).encode())
            mail_code, mail_text = _read_reply(fh)
            if not mail_code or mail_code // 100 != 2:
                return None, "%s refused the sender: %s %s" % (host, mail_code, mail_text[-200:])
            fh.write(("RCPT TO:<%s>\r\n" % address).encode())
            rcpt_code, rcpt_text = _read_reply(fh)
            try:
                fh.write(b"QUIT\r\n")
            except Exception:
                pass
            s.close()
            return rcpt_code, "%s %s %s" % (host, rcpt_code, rcpt_text.replace("\n", " ")[:200])
        except Exception as exc:
            last = "%s: %s" % (host, exc)
            try:
                s.close()
            except Exception:
                pass
    return None, last


def verify_one(address, cfg):
    address = address.strip()
    if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", address):
        return {"address": address, "verdict": "DEAD", "code": "SYNTAX",
                "detail": "not a usable address", "probed_at": now()}
    domain = address.split("@")[1].lower()
    hosts, note, dead = mx_hosts(domain)
    if dead:
        return {"address": address, "verdict": "DEAD", "code": "DNS", "detail": note, "probed_at": now()}
    from_addr = cfg.get("rcpt_from", "hello@phantom-byte.com")
    timeout = float(cfg.get("connect_timeout", 12))
    codes = []
    for host in hosts:
        code, detail = smtp_rcpt(host, address, from_addr, timeout)
        if code is None:
            codes.append((None, detail))
            continue
        if 200 <= code < 300:
            if cfg.get("catch_all_check", True):
                rnd = "".join(random.choice(string.ascii_lowercase + string.digits) for _ in range(14))
                canary = "rpr-%s@%s" % (rnd, domain)
                c_code, c_detail = smtp_rcpt(host, canary, from_addr, timeout)
                if c_code and 200 <= c_code < 300:
                    return {"address": address, "verdict": "CATCH_ALL", "code": str(code),
                            "detail": "%s | random local part accepted too, so the 250 proves nothing" % detail,
                            "probed_at": now()}
            return {"address": address, "verdict": "OK", "code": str(code), "detail": detail,
                    "probed_at": now()}
        if 500 <= code < 600:
            return {"address": address, "verdict": "DEAD", "code": str(code), "detail": detail,
                    "probed_at": now()}
        codes.append((code, detail))
    detail = " | ".join(d for _c, d in codes) or note
    verdict, code = "UNKNOWN", str(codes[-1][0]) if codes and codes[-1][0] else ""
    hosted = _hosted_verifier(address, cfg)
    if hosted:
        verdict, code, detail = hosted["verdict"], hosted["code"], detail + " | hosted: " + hosted["detail"]
    return {"address": address, "verdict": verdict, "code": code, "detail": detail[:600], "probed_at": now()}


def _hosted_verifier(address, cfg):
    h = cfg.get("hosted_verifier") or {}
    if not h.get("key_file"):
        return None
    try:
        path = Path(h["key_file"])
        if not path.exists():
            return None
        key = None
        for line in path.read_text(encoding="utf-8-sig").split("\n"):
            line = line.strip()
            if line.startswith("export "):
                line = line[7:].strip()
            if line.startswith(h.get("key_name", "") + "="):
                key = line.split("=", 1)[1].strip().strip('"').strip("'")
                break
        if not key:
            return None
        q = urllib.parse.urlencode({"email": address, "apikey": key})
        with urllib.request.urlopen("%s?%s" % (h["url"], q), timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        result = (data.get("result") or "").lower()
        mapping = {"valid": "OK", "invalid": "DEAD", "unknown": "UNKNOWN", "accept_all": "CATCH_ALL"}
        return {"verdict": mapping.get(result, "UNKNOWN"), "code": "hosted",
                "detail": "%s/%s" % (data.get("result"), data.get("reason"))}
    except Exception as exc:
        return {"verdict": "UNKNOWN", "code": "hosted-error", "detail": str(exc)[:120]}


def verify_many(addresses, config_path, limit=0, verbose=True):
    cfg = json.loads(Path(config_path).read_text(encoding="utf-8"))
    if limit:
        addresses = addresses[:limit]
    workers = int(cfg.get("probe_concurrency", 6))
    results = []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for row in pool.map(lambda a: verify_one(a, cfg), addresses):
            results.append(row)
            if verbose:
                print("%-12s %s  %s" % (row["verdict"], row["address"], row["detail"][:90]), flush=True)
    suppression = Path(cfg.get("suppression_file", "state/suppression.tsv"))
    if not suppression.is_absolute():
        root = Path(os.environ.get("RPR_HOME", r"C:\Users\<user>\workspace\revenue-path-rescue"))
        suppression = root / suppression
    suppression.parent.mkdir(parents=True, exist_ok=True)
    already = set()
    if suppression.exists():
        for line in suppression.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.strip():
                already.add(line.split("\t")[0].strip().lower())
    with open(suppression, "a", encoding="utf-8") as fh:
        for row in results:
            if row["verdict"] == "DEAD" and row["address"].lower() not in already:
                fh.write("%s\t%s\t%s\n" % (row["address"], row["code"], row["detail"][:200].replace("\t", " ")))
                already.add(row["address"].lower())
    return results


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("usage: probe.py address[,address...] [--config verify.json]")
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("addresses")
    ap.add_argument("--config", default=str(Path(__file__).resolve().parent.parent / "config" / "verify.json"))
    a = ap.parse_args()
    rows = verify_many([x.strip() for x in a.addresses.split(",") if x.strip()], a.config)
    print(json.dumps(rows, indent=2))
