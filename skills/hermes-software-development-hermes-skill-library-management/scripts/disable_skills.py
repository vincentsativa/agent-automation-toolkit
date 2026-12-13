#!/usr/bin/env python3
"""Disable or enable Hermes skills in config.yaml skills.disabled.

Usage:
  python disable_skills.py <name> [<name> ...]
  python disable_skills.py --enable <name> [<name> ...]

Refuses names with no SKILL.md on disk, refuses duplicates, keeps the list
sorted, preserves the file's original line endings, and parses the result
with PyYAML before writing anything.
"""
import argparse
import os
import re
import sys
from pathlib import Path


def hermes_home() -> Path:
    return Path(os.environ.get("HERMES_HOME") or (Path.home() / "AppData" / "Local" / "hermes"))


def skill_names(home: Path) -> set:
    names = set()
    for p in (home / "skills").rglob("SKILL.md"):
        names.add(os.path.basename(p.parent))
    for p in (home / "plugins").glob("*/skills/**/SKILL.md"):
        names.add(os.path.basename(p.parent))
    return names


def validate(text: str) -> dict:
    try:
        import yaml  # noqa: WPS433
    except ImportError:
        raise SystemExit("PyYAML missing: run with C:/Users/<user>/AppData/Local/Programs/Python/Python312/python.exe")
    return yaml.safe_load(text)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("names", nargs="+")
    ap.add_argument("--enable", action="store_true", help="remove names from skills.disabled")
    args = ap.parse_args()

    home = hermes_home()
    cfg_path = home / "config.yaml"
    raw = cfg_path.read_bytes()
    nl = "\r\n" if b"\r\n" in raw else "\n"
    text = raw.decode("utf-8").replace("\r\n", "\n")

    head, sep, rest = text.partition("  disabled:\n")
    if not sep:
        print("config.yaml has no skills.disabled block under skills:")
        return 2
    body, sep2, tail = rest.partition("\ncurator:")
    if not sep2:
        print("could not find the curator: block after skills.disabled")
        return 2

    entries = [ln.strip()[2:].strip() for ln in body.splitlines() if ln.strip().startswith("-")]
    existing = set(entries)
    ondisk = skill_names(home)

    unknown = [n for n in args.names if n not in ondisk]
    if unknown:
        print(f"refusing: no SKILL.md on disk for {unknown}")
        return 3

    for n in args.names:
        if args.enable:
            entries = [e for e in entries if e != n]
        elif n not in existing:
            entries.append(n)

    entries = sorted(dict.fromkeys(entries))
    new_body = "\n".join("    - " + e for e in entries)
    out = head + "  disabled:\n" + new_body + "\ncurator:" + tail

    cfg = validate(out)
    dis = cfg["skills"]["disabled"]
    if args.enable:
        assert not any(n in dis for n in args.names), "enable not applied"
    else:
        assert all(n in dis for n in args.names), "disable not applied"

    cfg_path.write_bytes(out.replace("\n", nl).encode("utf-8"))
    print(f"{'enabled' if args.enable else 'disabled'}: {', '.join(args.names)}")
    print(f"skills.disabled now holds {len(dis)} entries")
    return 0


if __name__ == "__main__":
    sys.exit(main())
