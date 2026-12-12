#!/usr/bin/env python3
"""Rebuild the four cron tables in the toolkit clone from the live jobs.json files.

Usage:  python rebuild_crons.py <repo-clone>

Field projection is the contract documented in crons/README.md. `runner` follows
`no_agent`, never the presence of a script. One-time jobs keep their schedule
object and are documented rather than dropped.
"""
import json, os, sys
import re

REPO = sys.argv[1] if len(sys.argv) > 1 else r'C:/Users/<user>/work/aat'
WORK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RULES = os.path.join(WORK, 'scripts', 'purge_rules.json')

PAIRS = {
    'hermes-cron-jobs.json':         r'C:/Users/<user>/work/src/wsl-hermes-backup/cron/jobs.json',
    'windows-hermes-cron-jobs.json': r'C:/Users/<user>/AppData/Local/hermes/cron/jobs.json',
    'fifi-cron-jobs.json':           r'C:/Users/<user>/AppData/Local/hermes/profiles/fifi/cron/jobs.json',
    'instabox-cron-jobs.json':       r'C:/Users/<user>/work/src/instabox-Hermes-agent/cron/jobs.json',
}
FIELDS = ['name', 'schedule', 'schedule_display', 'enabled', 'runner', 'no_agent',
          'script', 'model', 'provider', 'skills', 'deliver', 'instructions']

PH = 'this-was-my-smtp-password-and-then-i-made-the-repo-public'
RULES = dict(json.load(open(RULES))) if os.path.exists(RULES) else {}
BS = chr(92)
PATH_RULES = [
    ('.../<user>', '.../<user>'),
    ('C:/Users/<user>', 'C:/Users/<user>'),
    ('C:' + BS + BS + 'Users' + BS + BS + '<USER>', 'C:' + BS + BS + 'Users' + BS + BS + '<user>'),
    ('C:' + BS + 'Users' + BS + '<USER>', 'C:' + BS + 'Users' + BS + '<user>'),
    ('~', '~'),
    ('<USER>', '<USER>'),
]


def clean(v):
    if isinstance(v, str):
        v = re.sub(r'  +\u2014', '  -', v)
        v = v.replace(' \u2014 ', ', ').replace('\u2014', '-')
        for a, b in PATH_RULES:
            v = v.replace(a, b)
        for a, b in sorted(RULES.items(), key=lambda x: -len(x[0])):
            if a in v:
                v = v.replace(a, b)
        return v.replace('[REDACTED_PASSWORD]', PH)
    if isinstance(v, list):
        return [clean(x) for x in v]
    return v


def main():
    for out, path in PAIRS.items():
        if not os.path.exists(path):
            print('skip (no source):', out)
            continue
        d = json.load(open(path, encoding='utf-8', errors='replace'))
        jobs = d.get('jobs', d) if isinstance(d, dict) else d
        rows = []
        for j in jobs:
            no_agent = bool(j.get('no_agent'))
            row = {
                'name': j.get('name'), 'schedule': j.get('schedule'),
                'schedule_display': j.get('schedule_display') or j.get('schedule'),
                'enabled': bool(j.get('enabled')),
                'runner': 'deterministic-script' if no_agent else 'agent-prompt',
                'no_agent': no_agent, 'script': j.get('script'),
                'model': j.get('model'), 'provider': j.get('provider'),
                'skills': j.get('skills') or [], 'deliver': j.get('deliver'),
                'instructions': j.get('instructions') or j.get('prompt'),
            }
            rows.append({k: clean(row.get(k)) for k in FIELDS})
        rows.sort(key=lambda r: (r['name'] or '').lower())
        dest = os.path.join(REPO, 'crons', out)
        with open(dest, 'w', encoding='utf-8', newline='\n') as fh:
            json.dump(rows, fh, indent=2, ensure_ascii=False)
            fh.write('\n')
        print(f'{out}: {len(rows)} jobs, {sum(1 for r in rows if r["no_agent"])} no_agent')


if __name__ == '__main__':
    main()
