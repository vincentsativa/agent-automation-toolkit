#!/usr/bin/env python3
"""Re-export every agent home into the agent-automation-toolkit clone.

Usage:  python export_skills.py <repo-clone>

Reads the five agent homes, works out which skills the repo does not have under
any prefix, copies them with the naming contract, refreshes every Pi skill, adds
the missing scripts and the Pi extensions, and scrubs everything as it writes.

Nothing in this file is a credential. The secrets it scrubs are read at run time
from the live .env files and from the git history of the clone.
"""
import json, os, re, shutil, subprocess, sys

REPO = sys.argv[1] if len(sys.argv) > 1 else r'C:/Users/<user>/work/aat'
SK = os.path.join(REPO, 'skills')
WORK = os.path.dirname(os.path.abspath(__file__))

# ---- where every agent lives -------------------------------------------------
SRC = {
    'hermes':         r'C:/Users/<user>/work/src/wsl-hermes-backup/skills',
    'windows-hermes': r'C:/Users/<user>/AppData/Local/hermes/skills',
    'fifi':           r'C:/Users/<user>/AppData/Local/hermes/profiles/fifi/skills',
    'instabox':       r'C:/Users/<user>/work/src/instabox-Hermes-agent/skills',
    'pi':             r'C:/Users/<user>/.pi/agent/skills',
}
PRIORITY = ['hermes', 'windows-hermes', 'fifi', 'instabox', 'pi']
ENV_FILES = [
    r'C:/Users/<user>/work/secrets/wsl.env',
    r'C:/Users/<user>/work/secrets/windows-hermes-backup.env',
    r'C:/Users/<user>/work/secrets/fifi-hermes-backup.env',
]
CRON_FILES = [
    r'C:/Users/<user>/work/src/wsl-hermes-backup/cron/jobs.json',
    r'C:/Users/<user>/AppData/Local/hermes/cron/jobs.json',
    r'C:/Users/<user>/AppData/Local/hermes/profiles/fifi/cron/jobs.json',
    r'C:/Users/<user>/work/src/instabox-Hermes-agent/cron/jobs.json',
]
PI_SCRIPTS = r'C:/Users/<user>/.pi/agent/scripts'
WIN_SCRIPTS = r'C:/Users/<user>/AppData/Local/hermes/scripts'
PI_EXTS = r'C:/Users/<user>/.pi/agent/extensions'

PW_PLACEHOLDER = 'this-was-my-smtp-password-and-then-i-made-the-repo-public'
BS = chr(92)
SKIP_DIRS = {'.git', '.venv', 'node_modules', '__pycache__', 'site-packages', '.hub',
             '.locks', '.curator_backups', '.claude', '.cache'}
SKIP_EXT = {'.pdf', '.png', '.jpg', '.jpeg', '.gif', '.webp', '.zip', '.gz', '.tar',
            '.ico', '.mp4', '.mp3', '.woff', '.woff2', '.ttf', '.otf', '.so', '.bin'}
SKIP_NAMES = {'.env', 'secrets.json', 'auth.json', 'models-store.json', 'trust.json'}
SKIP_PAT = re.compile(r'(\.bak|\.usage\.json|\.log$|\.lock$|^curator_|\.env$)')
EM = '\u2014'


# ---- secrets ---------------------------------------------------------------
def env_secrets():
    keys = re.compile(r'(?i)(pass|token|secret|api_?key|_key)')
    out = []
    for f in ENV_FILES:
        if not os.path.exists(f):
            continue
        for line in open(f, encoding='utf-8', errors='replace'):
            if '=' not in line or line.strip().startswith('#'):
                continue
            k, v = line.split('=', 1)
            k, v = k.strip(), v.strip().strip('"\'')
            if keys.search(k) and len(v) >= 10 and not v.lower().startswith(
                    ('http', 'your_', 'replace', '<', '${'))                     and v != PW_PLACEHOLDER and 'REDACTED' not in v:
                out.append(v)
    return out


def cron_passwords():
    """Plaintext SMTP passwords written into cron prompts as `pass <value>`.

    The gate only sees `label = value` shapes, so a password in prose (`pass X`)
    slipped out once. Read it from the live jobs.json and scrub it like any other.
    """
    pat = re.compile(r'(?i)\bpass(?:word)?\b[\s:=]*([^\s"\'`,;)]{8,})')
    vals = set()
    for f in CRON_FILES:
        if not os.path.exists(f):
            continue
        try:
            d = json.load(open(f, encoding='utf-8', errors='replace'))
        except Exception:
            continue
        jobs = d.get('jobs', d) if isinstance(d, dict) else d
        for j in jobs:
            if not isinstance(j, dict):
                continue
            txt = j.get('prompt') or j.get('instructions') or ''
            for m in pat.finditer(txt):
                v = m.group(1)
                if (len(v) >= 10 and any(c.isdigit() for c in v)
                        and not v.lower().startswith(('http', 'your_', 'replace', '<', '${'))
                        and v != PW_PLACEHOLDER and 'REDACTED' not in v):
                    vals.add(v)
    return vals


def skill_password():
    p = r'C:/Users/<user>/.pi/agent/skills/email-sender/SKILL.md'
    if not os.path.exists(p):
        return set()
    m = re.search(r'(?im)^\s*-\s*\*\*Password:?\*\*\s*(.+)$',
                  open(p, encoding='utf-8', errors='replace').read())
    if not m:
        return set()
    v = m.group(1).strip().strip(';').strip()
    return set() if not v or 'REDACTED' in v or v == PW_PLACEHOLDER else {v}


def history_passwords():
    """Every SMTP password ever committed to this clone."""
    out = subprocess.run(['git', '-C', REPO, 'rev-list', '--objects', '--all'],
                         capture_output=True, text=True).stdout.splitlines()
    shas = {l.split(' ', 1)[0] for l in out if l.endswith('send_pinterest_email.py')}
    vals = set()
    for sha in shas:
        data = subprocess.run(['git', '-C', REPO, 'cat-file', '-p', sha],
                              capture_output=True).stdout.decode('utf-8', 'replace')
        for m in re.finditer(r'SMTP_PASS\s*=\s*["\']([^"\']{8,})["\']', data):
            if 'REDACTED' not in m.group(1) and m.group(1) != PW_PLACEHOLDER:
                vals.add(m.group(1))
    return vals


SECRETS = [(v, PW_PLACEHOLDER) for v in (skill_password() | history_passwords()
                                          | cron_passwords())]
SECRETS += [(v, '[REDACTED_SECRET]') for v in env_secrets()]
SECRETS.sort(key=lambda x: -len(x[0]))

EMAIL_OK = {'hello@phantom-byte.com'}
PATTERNS = [
    (re.compile(r'ghp_[A-Za-z0-9]{30,}'), '[REDACTED_TOKEN]'),
    (re.compile(r'github_pat_[A-Za-z0-9_]{20,}'), '[REDACTED_TOKEN]'),
    (re.compile(r'\bsk-[A-Za-z0-9_\-]{20,}'), '[REDACTED_KEY]'),
    (re.compile(r'AIza[0-9A-Za-z_\-]{30,}'), '[REDACTED_KEY]'),
    (re.compile(r'AKIA[0-9A-Z]{16}'), '[REDACTED_KEY]'),
    (re.compile(r'xox[abpr]-[A-Za-z0-9\-]{10,}'), '[REDACTED_TOKEN]'),
    (re.compile(r'\b\d{8,10}:[A-Za-z0-9_\-]{30,}\b'), '[REDACTED_TOKEN]'),
    (re.compile(r'eyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}'),
     '[REDACTED_TOKEN]'),
    (re.compile(r'(?i)(bearer\s+)[A-Za-z0-9\-._~+/]{20,}'), r'\1[REDACTED_TOKEN]'),
    (re.compile(r'\b[A-Za-z0-9_\-]{40,}\b(?=[^A-Za-z0-9_\-]*$)'), None),  # report only
]
PATH_RULES = [
    ('.../<user>', '.../<user>'),
    ('C:/Users/<user>', 'C:/Users/<user>'),
    ('C:' + BS + BS + 'Users' + BS + BS + '<USER>', 'C:' + BS + BS + 'Users' + BS + BS + '<user>'),
    ('C:' + BS + 'Users' + BS + '<USER>', 'C:' + BS + 'Users' + BS + '<user>'),
    ('~', '~'),
]


def scrub(text):
    for a, b in SECRETS:
        if a in text:
            text = text.replace(a, b)
    for pat, rep in PATTERNS:
        if rep is not None:
            text = pat.sub(rep, text)
    for a, b in PATH_RULES:
        text = text.replace(a, b)
    text = text.replace('<USER>', '<USER>')
    text = re.sub(r'(?<=\S) ' + EM + ' ', ', ', text)
    text = re.sub(r'( {2,})' + EM, lambda m: m.group(1) + '-', text)
    text = text.replace(EM, '-')

    def mail(m):
        a = m.group(0)
        if a.lower() in EMAIL_OK or a.lower().endswith('example.com'):
            return a
        if re.search(r'noreply|no-reply|github\.com$', a, re.I):
            return a
        return '[REDACTED_EMAIL]'
    return re.sub(r'[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}', mail, text)


def copy_tree(src_dir, dst_dir, notes):
    for dp, dn, fn in os.walk(src_dir):
        rel = os.path.relpath(dp, src_dir)
        parts = [] if rel == '.' else rel.split(os.sep)
        if any(p in SKIP_DIRS for p in parts):
            continue
        for f in fn:
            if f in SKIP_NAMES or SKIP_PAT.search(f):
                continue
            if os.path.splitext(f)[1].lower() in SKIP_EXT:
                continue
            fp = os.path.join(dp, f)
            if os.path.getsize(fp) > 400 * 1024:
                notes.append('size-skip ' + fp)
                continue
            raw = open(fp, 'rb').read()
            if b'\x00' in raw[:2048]:
                continue
            out = os.path.join(dst_dir, rel, f) if parts else os.path.join(dst_dir, f)
            os.makedirs(os.path.dirname(out), exist_ok=True)
            open(out, 'w', encoding='utf-8', newline='').write(
                scrub(raw.decode('utf-8', 'replace')))


# ---- skill discovery -------------------------------------------------------
def leaves(root):
    out = []
    for dp, dn, fn in os.walk(root):
        rel = os.path.relpath(dp, root)
        if rel == '.':
            continue
        parts = rel.split(os.sep)
        if any(p in SKIP_DIRS for p in parts):
            continue
        if 'SKILL.md' in fn:
            out.append(rel)
    return out


def clean(name):
    return re.sub(r'\.(archived|removed.*|backup.*|bak.*)$', '', name)


def repo_key(dirname):
    for pre in ('hermes-archive-', 'windows-hermes-archive-', 'hermes-', 'windows-hermes-',
                'fifi-', 'instabox-', 'pi-'):
        if dirname.startswith(pre):
            return clean(dirname[len(pre):])
    return clean(dirname)


def source_keys(rel):
    parts = rel.split(os.sep)
    cat, leaf = parts[0], clean(parts[-1])
    if cat in ('', '.archive') or cat == leaf:
        return {leaf}
    return {cat + '-' + leaf, leaf}


def dest_name(src, rel):
    parts = rel.split(os.sep)
    archived = '.archive' in parts
    cat, leaf = parts[0], clean(parts[-1])
    prefix = 'pi-' if src == 'pi' else 'hermes-'
    if archived:
        return f'{prefix}archive-{leaf}'
    if cat in ('', '.archive') or cat == leaf:
        return prefix + leaf
    return f'{prefix}{cat}-{leaf}'


def main():
    notes, added = [], []
    have = {repo_key(n) for n in os.listdir(SK)}
    for src in PRIORITY:
        root = SRC[src]
        if not os.path.isdir(root):
            notes.append('missing source ' + root)
            continue
        for rel in sorted(leaves(root)):
            if source_keys(rel) & have:
                continue
            dst = os.path.join(SK, dest_name(src, rel))
            if os.path.isdir(dst):
                continue
            copy_tree(os.path.join(root, rel), dst, notes)
            added.append(os.path.basename(dst))
    # every Pi skill is refreshed, not just the missing ones
    for d in sorted(os.listdir(SRC['pi'])):
        sd = os.path.join(SRC['pi'], d)
        if not os.path.isdir(sd):
            continue
        dst = os.path.join(SK, 'pi-' + d)
        if os.path.isdir(dst):
            shutil.rmtree(dst)
        copy_tree(sd, dst, notes)
    # scripts that are not in the repo yet, by basename
    repo_scripts = {f for _, _, fs in os.walk(os.path.join(REPO, 'scripts')) for f in fs}
    for src_dir, dst_dir in ((PI_SCRIPTS, 'scripts/github'),
                             (PI_SCRIPTS, 'scripts/devops'),
                             (WIN_SCRIPTS, 'scripts/windows-hermes')):
        for f in sorted(os.listdir(src_dir)):
            fp = os.path.join(src_dir, f)
            if not os.path.isfile(fp) or f in repo_scripts:
                continue
            if f in SKIP_NAMES or SKIP_PAT.search(f):
                continue
            out = os.path.join(REPO, dst_dir, f)
            if os.path.exists(out):
                continue
            os.makedirs(os.path.dirname(out), exist_ok=True)
            open(out, 'w', encoding='utf-8', newline='').write(
                scrub(open(fp, encoding='utf-8', errors='replace').read()))
            added.append(dst_dir + '/' + f)
    # Pi harness extensions
    for dp, dn, fn in os.walk(PI_EXTS):
        dn[:] = [d for d in dn if d not in ('node_modules', '__pycache__', '.git')]
        rel = os.path.relpath(dp, PI_EXTS)
        for f in fn:
            out = os.path.join(REPO, 'extensions/pi', '' if rel == '.' else rel, f)
            os.makedirs(os.path.dirname(out), exist_ok=True)
            open(out, 'w', encoding='utf-8', newline='').write(
                scrub(open(os.path.join(dp, f), encoding='utf-8', errors='replace').read()))
    json.dump({a: b for a, b in SECRETS}, open(os.path.join(WORK, 'purge_rules.json'), 'w'))
    gate = subprocess.run(['python', os.path.join(WORK, 'leak_gate.py'), REPO],
                          capture_output=True, text=True)
    print(gate.stdout.strip()[-4000:])
    if gate.returncode:
        print('EXPORT IS NOT PUBLISHABLE: fix the hits above before committing')
    print(f'skills added: {len(added)}')
    for a in added:
        print('  +', a)
    for n in notes:
        print('  !', n)


if __name__ == '__main__':
    main()
