#!/usr/bin/env python3
"""Audit Hermes skill usage: stale, never used, disabled, archived.

Usage: python skill_usage_audit.py [--days 90] [--all]
Prints the denominator, used-but-stale skills, and never-used skills.
"""
import argparse
import datetime as dt
import json
import os
import re
import sys
from pathlib import Path


def hermes_home() -> Path:
    return Path(os.environ.get("HERMES_HOME") or (Path.home() / "AppData" / "Local" / "hermes"))


def load_disabled(cfg: str) -> set:
    m = re.search(r"^  disabled:\s*\n((?:    - .*\n)+)", cfg, re.M)
    if not m:
        return set()
    return {line.strip()[2:].strip() for line in m.group(1).splitlines() if line.strip().startswith("-")}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=90)
    ap.add_argument("--all", action="store_true", help="include disabled skills in the output")
    args = ap.parse_args()

    home = hermes_home()
    skills_dir = home / "skills"
    usage_path = skills_dir / ".usage.json"
    cfg_path = home / "config.yaml"
    for p in (usage_path, cfg_path):
        if not p.exists():
            print(f"missing: {p}")
            return 2

    usage = json.loads(usage_path.read_text(encoding="utf-8"))
    cfg = cfg_path.read_text(encoding="utf-8")  # universal newlines
    disabled = load_disabled(cfg)

    ondisk = {}
    for p in list(skills_dir.rglob("SKILL.md")) + list((home / "plugins").glob("*/skills/**/SKILL.md")):
        ondisk.setdefault(os.path.basename(p.parent), p)

    cutoff = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=args.days)
    seen, stale, never, skipped = set(), [], [], []

    def rec_for(name):
        rec = usage.get(name)
        if rec is None:
            for k, v in usage.items():
                if os.path.basename(k) == name:
                    return v
        return rec

    for name in sorted(ondisk):
        if name in seen:
            continue
        seen.add(name)
        rec = rec_for(name) or {}
        if rec.get("state") != "active":
            skipped.append((name, rec.get("state")))
            continue
        if name in disabled and not args.all:
            continue
        stamps = [x for x in (rec.get("last_used_at"), rec.get("last_viewed_at")) if x]
        counts = f"{rec.get('use_count', 0)} uses / {rec.get('view_count', 0)} views"
        if not stamps:
            never.append((name, counts))
            continue
        ts = max(dt.datetime.fromisoformat(s) for s in stamps)
        if ts < cutoff:
            stale.append((ts.date().isoformat(), name, counts))

    enabled_active = len(seen) - len(skipped) - len([n for n in seen if n in disabled])
    print(f"window: last {args.days} days (cutoff {cutoff.date().isoformat()})")
    print(f"on disk: {len(seen)} | enabled active: {enabled_active} | disabled: {len(disabled)} | archived/other: {len(skipped)}")
    print(f"\nUSED BUT STALE ({len(stale)})")
    for d, n, c in sorted(stale):
        print(f"  {d}  {n}  ({c})")
    print(f"\nNEVER USED ({len(never)})")
    for n, c in never:
        print(f"  {n}")
    if args.all:
        print(f"\nDISABLED ({len(disabled)})")
        for n in sorted(disabled):
            print(f"  {n}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
