#!/usr/bin/env python3
"""Report Hermes skill usage for one profile from its message store.

Usage:
    python skill_usage_report.py --profile-dir <profiles/NAME> [--days 90]

Prints per-skill skill_view/skill_manage counts with last-used date, the
never-used list, and skills auto-loaded by cron jobs (which leave no
skill_view call). Read-only: opens state.db with mode=ro.
"""
import argparse
import collections
import datetime
import glob
import json
import os
import re
import sqlite3
import sys


def declared_names(skills_root):
    names = {}
    for path in glob.glob(os.path.join(skills_root, "**", "SKILL.md"), recursive=True):
        d = os.path.basename(os.path.dirname(path))
        head = open(path, encoding="utf-8", errors="replace").read(400)
        m = re.search(r"^name:\s*(.+)$", head, re.M)
        names[d] = m.group(1).strip().strip("'\"") if m else d
    return names


def usage_rows(db_path):
    con = sqlite3.connect("file:%s?mode=ro" % db_path.replace("\\", "/"), uri=True)
    rows = con.execute(
        "select timestamp, tool_name, tool_calls from messages "
        "where tool_calls like '%skill_view%' or tool_calls like '%skill_manage%'"
    ).fetchall()
    con.close()
    counts, last = collections.Counter(), {}
    for ts, tool_name, calls in rows:
        try:
            arr = json.loads(calls or "[]")
        except ValueError:
            continue
        for call in arr:
            fn = (call.get("function") or {}).get("name") or call.get("name")
            if fn not in ("skill_view", "skill_manage"):
                continue
            args = (call.get("function") or {}).get("arguments") or call.get("arguments") or {}
            if isinstance(args, str):
                try:
                    args = json.loads(args)
                except ValueError:
                    args = {}
            name = (args.get("name") or "").strip()
            if not name:
                continue
            counts[name] += 1
            last[name] = max(last.get(name, 0.0), float(ts))
    return counts, last


def cron_referenced(profile_dir):
    path = os.path.join(profile_dir, "cron", "jobs.json")
    if not os.path.exists(path):
        return set()
    try:
        data = json.load(open(path, encoding="utf-8"))
    except ValueError:
        return set()
    jobs = data if isinstance(data, list) else data.get("jobs", [])
    if isinstance(jobs, dict):
        jobs = list(jobs.values())
    out = set()
    for job in jobs:
        for s in (job.get("skills") or []):
            if isinstance(s, str):
                out.add(s)
        if isinstance(job.get("skill"), str) and job["skill"]:
            out.add(job["skill"])
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--profile-dir", default=os.environ.get("HERMES_PROFILE_DIR"))
    a = ap.parse_args()
    if not a.profile_dir:
        sys.exit("need --profile-dir (e.g. %LOCALAPPDATA%/hermes/profiles/<name>)")
    db = os.path.join(a.profile_dir, "state.db")
    skills_root = os.path.join(a.profile_dir, "skills")
    counts, last = usage_rows(db)
    by_name = {}
    for d, n in sorted(declared_names(skills_root).items()):
        by_name.setdefault(n, d)
    cron = cron_referenced(a.profile_dir)
    fmt = lambda t: datetime.datetime.fromtimestamp(t).strftime("%Y-%m-%d") if t else "never"
    print("%-52s %5s  %s" % ("skill", "calls", "last_used"))
    for name in sorted(by_name, key=lambda n: (-counts.get(n, 0), n)):
        print("%-52s %5d  %s" % (name, counts.get(name, 0), fmt(last.get(name, 0))))
    never = [n for n in by_name if not counts.get(n) and n not in cron]
    print("\nnever used in store (%d):" % len(never))
    for n in never:
        print("  " + n)
    if cron:
        print("\nauto-loaded by cron, so not evidence of disuse:")
        for n in sorted(cron):
            print("  " + n)


if __name__ == "__main__":
    main()
