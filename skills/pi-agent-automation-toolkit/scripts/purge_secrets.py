#!/usr/bin/env python3
"""Remove every known secret from every commit of the clone, then force-push.

Usage:  cd <repo-clone>
        python purge_secrets.py            # rewrite history only
        python purge_secrets.py --push     # rewrite, clean refs, force-push

The rules come from scripts/purge_rules.json, written by export_skills.py: the
current SMTP password, every SMTP password still in history, and every value of a
secret-looking key in the agent .env files.

Three traps are handled here and each one costs a rebuild if missed:
  1. filter-branch must be given a NATIVE Windows path in Git Bash. /c/Users/...
     is not translated for the python child and the tree filter fails silently.
  2. refs/original holds the pre-rewrite commits and keeps the secret reachable
     until it is deleted. Delete it, expire the reflog, gc --prune=now.
  3. the remote keeps the old objects after a force-push, so a fetch by old SHA
     still succeeds. Only GitHub support or deleting the repository clears that.
"""
import json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
RULES = os.path.join(HERE, 'purge_rules.json')
CLONE = os.getcwd()
WALKER = os.path.join(HERE, '_purge_walk.py')

WALK = '''import json, os, sys
rules = json.load(open(sys.argv[1]))
for dp, dn, fn in os.walk('.'):
    if '.git' in dp.split(os.sep):
        continue
    for f in fn:
        fp = os.path.join(dp, f)
        try:
            raw = open(fp, 'rb').read()
        except Exception:
            continue
        if b'\\x00' in raw[:2048]:
            continue
        t = raw.decode('utf-8', 'replace')
        o = t
        for a, b in rules.items():
            if a in t:
                t = t.replace(a, b)
        if t != o:
            open(fp, 'wb').write(t.encode('utf-8'))
'''


def run(*cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def main():
    rules = json.load(open(RULES))
    print(f'{len(rules)} literals to purge')
    open(WALKER, 'w').write(WALK)
    env = dict(os.environ, FILTER_BRANCH_SQUELCH_WARNING='1')
    r = run('git', 'filter-branch', '-f', '--tree-filter',
            f'python {WALKER.replace(chr(92), "/")} {RULES.replace(chr(92), "/")}',
            '--', '--all')
    if r.returncode:
        print(r.stdout[-2000:], r.stderr[-2000:])
        sys.exit(1)
    refs = run('git', 'for-each-ref', '--format=%(refname)', 'refs/original').stdout.split()
    for ref in refs:
        run('git', 'update-ref', '-d', ref)
    run('git', 'reflog', 'expire', '--expire=now', '--all')
    run('git', 'gc', '-q', '--prune=now')
    gate = run('python', os.path.join(HERE, 'leak_gate.py'), '--history')
    print(gate.stdout.strip()[-2000:])
    if gate.returncode:
        print('REFUSING TO PUSH: the leak gate failed')
        sys.exit(1)
    if '--push' in sys.argv:
        p = run('git', 'push', '--force', '--no-verify', 'origin', 'main')
        print(p.stdout + p.stderr)
    print('rewritten; verify with verify_export.py before believing it')


if __name__ == '__main__':
    main()
