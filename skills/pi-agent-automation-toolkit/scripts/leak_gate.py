#!/usr/bin/env python3
"""Deny-by-default leak gate for the toolkit export. Fails closed.

    python leak_gate.py <dir>       scan the files git would publish in that tree
    python leak_gate.py --history   scan every reachable git object (secrets only)

Exit 0 clean, exit 1 do not publish.

Rules, and why each one is here:
  * forbidden filename      .env, secrets.json, auth.json. Two real keys went out
                            inside such files because a copy loop only knew `.env`.
  * vendor shapes           the exact token formats.
  * credential assignment   the miss that leaked a token twice: a credential-named
                            label with an opaque value after it, in any decoration.
                            Catches `access_token=...`, `SMTP_PASS = "..."` and
                            ``**Access Token:** `...` ``. The value must be 20+
                            characters, carry a digit, and not be a plain
                            identifier or an illustrative phrase.
  * known literals          every value from the agent env files, written by
                            export_skills.py into purge_rules.json.
  * identity and prose      <USER>, ~, the em dash. Tree scans only.

Deliberately not rules: bare long strings and personal email addresses. Both were
tried and produced hundreds of false positives on ordinary prose, and a gate that
cries wolf is a gate that gets bypassed.
"""
import json, os, re, subprocess, sys

EM = '\u2014'
NUL = chr(0)
HERE = os.path.dirname(os.path.abspath(__file__))
RULES = os.path.join(HERE, 'purge_rules.json')

FORBIDDEN_NAME = re.compile(
    r'(\.env|\.env\..*|[a-z0-9_.-]+\.env|secrets\.json|auth\.json|trust\.json|'
    r'models-store\.json)$', re.I)

SHAPES = [
    ('github token', re.compile(r'\b(gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})')),
    ('openai style key', re.compile(r'\bsk-[A-Za-z0-9_\-]{20,}')),
    ('google key', re.compile(r'\bAIza[0-9A-Za-z_\-]{30,}')),
    ('aws key', re.compile(r'\bAKIA[0-9A-Z]{16}\b')),
    ('slack token', re.compile(r'\bxox[abpr]-[A-Za-z0-9\-]{10,}')),
    ('telegram bot token', re.compile(r'\b\d{8,10}:[A-Za-z0-9_\-]{30,}\b')),
    ('jwt', re.compile(r'\beyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}')),
    ('bearer', re.compile(r'(?i)\bbearer\s+[A-Za-z0-9\-._~+/]{20,}')),
    ('private key', re.compile(r'-----BEGIN (RSA|OPENSSH|EC|PGP) PRIVATE KEY-----')),
    ('instabox key', re.compile(r'\bibk_[A-Za-z0-9]{20,}')),
    ('credential assignment', re.compile(
        r'(?i)(?<![A-Za-z_])[\w.-]*(?:pass(?:word)?|pwd|token|secret|api[_-]?key|'
        r'access[_-]?key|client[_-]?secret|auth[_-]?key)[\w.-]*["\'`*)\]]*\s*[=:]\s*'
        r'[\s"\'`*_\[({]{0,8}([A-Za-z0-9_\-]{20,})')),
]

PLACEHOLDER = re.compile(
    r'(REDACTED|this-was-my-smtp-password|<user>|<USER>|your|xxx|placeholder|'
    r'changeme|example)', re.I)

SKIP_EXT = {'.png', '.jpg', '.jpeg', '.gif', '.webp', '.ico', '.pdf', '.zip', '.gz',
            '.woff', '.woff2', '.ttf', '.otf', '.so', '.bin', '.mp4', '.mp3'}
SKIP_DIRS = {'.git', 'node_modules', '__pycache__', '.venv', 'site-packages'}


def load_literals():
    if not os.path.exists(RULES):
        return []
    d = json.load(open(RULES))
    keys = list(d.keys()) if isinstance(d, dict) else [a for a, _ in d]
    return [k for k in keys if k and not PLACEHOLDER.search(k)]


def scan_text(path, text, problems, literals, secrets_only=False):
    for lit in literals:
        if lit in text:
            problems.append((path, 'known secret', lit[:2] + '***'))
    for name, pat in SHAPES:
        for m in pat.finditer(text):
            val = m.group(1) if m.groups() else m.group(0)
            if PLACEHOLDER.search(val):
                continue
            if re.fullmatch(r'[a-z0-9_]+', val):
                continue
            if not any(c.isdigit() for c in val):
                continue
            problems.append((path, name, val[:2] + '***'))
    if secrets_only:
        return
    if '<USER>' in text:
        problems.append((path, 'windows username', '<USER>'))
    if '~' in text:
        problems.append((path, 'wsl home path', '~'))
    if EM in text:
        problems.append((path, 'em dash', ''))


def tracked(root):
    r = subprocess.run(['git', '-C', root, 'ls-files', '-z'], capture_output=True)
    if r.returncode:
        return None
    return {os.path.normcase(os.path.abspath(os.path.join(root, f)))
            for f in r.stdout.decode('utf-8', 'replace').split(NUL) if f}


def scan_tree(root, problems, literals):
    allowed = tracked(root)
    for dp, dn, fn in os.walk(root):
        dn[:] = [d for d in dn if d not in SKIP_DIRS]
        for f in fn:
            fp = os.path.join(dp, f)
            rel = os.path.relpath(fp, root)
            key = os.path.normcase(os.path.abspath(fp))
            if FORBIDDEN_NAME.search(f):
                if allowed is None or key in allowed:
                    problems.append((rel, 'forbidden file', f))
                continue
            if os.path.splitext(f)[1].lower() in SKIP_EXT:
                continue
            if allowed is not None and key not in allowed:
                continue
            try:
                raw = open(fp, 'rb').read()
            except Exception:
                continue
            if NUL.encode() in raw[:2048]:
                continue
            scan_text(rel, raw.decode('utf-8', 'replace'), problems, literals)


def scan_history(problems, literals):
    objs = subprocess.run(['git', 'rev-list', '--objects', '--all'],
                          capture_output=True, text=True).stdout.splitlines()
    shas = {l.split(' ')[0] for l in objs}
    p = subprocess.Popen(['git', 'cat-file', '--batch'],
                         stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    for sha in shas:
        p.stdin.write((sha + '\n').encode()); p.stdin.flush()
        hdr = p.stdout.readline().decode(errors='replace').split()
        if len(hdr) < 3:
            continue
        data = p.stdout.read(int(hdr[2])); p.stdout.read(1)
        if NUL.encode() in data[:2048]:
            continue
        scan_text('blob ' + sha[:8], data.decode('utf-8', 'replace'), problems, literals,
                  secrets_only=True)
    return len(shas)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    literals = load_literals()
    problems = []
    if '--history' in sys.argv:
        print('objects scanned:', scan_history(problems, literals))
    root = args[0] if args else '.'
    if os.path.isdir(root):
        scan_tree(root, problems, literals)
    if problems:
        print(f'BLOCKED: {len(problems)} hits')
        seen = set()
        for path, why, sample in problems:
            if (path, why) in seen:
                continue
            seen.add((path, why))
            print(f'  {path}: {why} {sample}')
        return 1
    print('clean')
    return 0


if __name__ == '__main__':
    sys.exit(main())
