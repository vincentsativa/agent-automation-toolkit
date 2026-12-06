#!/usr/bin/env python3
"""Prove the pushed repository is clean and the README numbers are true.

Usage:  python verify_export.py [owner/repo]

Clones the public repo to a temp directory and measures it: counts, every secret
literal from purge_rules.json across all reachable objects, home paths, em dashes,
env files. Prints the numbers to paste into the report. Exit 1 on any hit.
"""
import json, os, re, shutil, subprocess, sys, tempfile

REPO_SLUG = sys.argv[1] if len(sys.argv) > 1 else 'vincentsativa/agent-automation-toolkit'
HERE = os.path.dirname(os.path.abspath(__file__))
RULES = os.path.join(HERE, 'purge_rules.json')
EM = '\u2014'


def main():
    tmp = tempfile.mkdtemp(prefix='aat-verify-')
    clone = os.path.join(tmp, 'repo')
    if subprocess.run(['git', 'clone', '-q', f'https://github.com/{REPO_SLUG}', clone]).returncode:
        print('clone failed')
        return 1
    rules = json.load(open(RULES)) if os.path.exists(RULES) else {}

    def count(*cmd):
        return subprocess.run(cmd, cwd=clone, capture_output=True, text=True).stdout.strip()

    scripts = sum(len(f) for _, _, f in os.walk(os.path.join(clone, 'scripts')))
    skills = len(os.listdir(os.path.join(clone, 'skills')))
    exts = sum(len(f) for _, _, f in os.walk(os.path.join(clone, 'extensions')))
    cron = 0
    for f in os.listdir(os.path.join(clone, 'crons')):
        if f.endswith('.json'):
            cron += len(json.load(open(os.path.join(clone, 'crons', f), encoding='utf-8')))
    print(f'scripts {scripts} | skills {skills} | extensions {exts} | cron jobs {cron}')
    print('HEAD', count('git', 'rev-parse', '--short', 'HEAD'))

    problems = []
    for dp, dn, fn in os.walk(clone):
        if '.git' in dp.split(os.sep):
            continue
        for f in fn:
            fp = os.path.join(dp, f)
            if f.endswith('.env'):
                problems.append('env file ' + fp)
            try:
                t = open(fp, encoding='utf-8', errors='replace').read()
            except Exception:
                continue
            for a in rules:
                if a in t:
                    problems.append('secret in ' + fp)
            if '<USER>' in t:
                problems.append('username in ' + fp)
            if '~' in t:
                problems.append('wsl home path in ' + fp)
            if EM in t:
                problems.append('em dash in ' + fp)

    objs = subprocess.run(['git', 'rev-list', '--objects', '--all'], cwd=clone,
                          capture_output=True, text=True).stdout.splitlines()
    shas = {l.split(' ')[0] for l in objs}
    p = subprocess.Popen(['git', 'cat-file', '--batch'], cwd=clone,
                         stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    for sha in shas:
        p.stdin.write((sha + '\n').encode()); p.stdin.flush()
        hdr = p.stdout.readline().decode(errors='replace').split()
        if len(hdr) < 3:
            continue
        data = p.stdout.read(int(hdr[2])); p.stdout.read(1)
        if b'\x00' in data[:2048]:
            continue
        for a in rules:
            if a.encode() in data:
                problems.append('secret in history ' + sha[:8])
                break
    print('reachable objects scanned:', len(shas))
    shutil.rmtree(tmp, ignore_errors=True)
    if problems:
        print('PROBLEMS', len(problems))
        for x in problems[:20]:
            print('  ', x)
        return 1
    print('clean: no secrets, no usernames, no home paths, no em dashes')
    return 0


if __name__ == '__main__':
    sys.exit(main())
