#!/usr/bin/env bash
# Rebuild the instabox Hermes backup and push it to GitHub. Safe to run any time.
set -uo pipefail

OUT=/data/home/.hermes/cache/scratch/instabox-Hermes-agent
SCRIPT=/data/home/.hermes/skills/productivity/instabox-backup/scripts/build_backup.py
REMOTE=https://github.com/vincentsativa/instabox-Hermes-agent.git
REPO=vincentsativa/instabox-Hermes-agent

cd "$OUT" || { echo "FATAL: staging dir missing: $OUT"; exit 1; }
git remote remove origin 2>/dev/null || true
git remote add origin "$REMOTE"
export GIT_TERMINAL_PROMPT=0

if ! git fetch -q origin main; then
    echo "FATAL: git fetch failed; check the token in /data/home/.hermes/.env"
    exit 1
fi
git reset -q --hard origin/main

python3 "$SCRIPT" | tail -2

git add -A
if git diff --cached --quiet; then
    echo "no changes since last backup; head $(git rev-parse --short HEAD)"
else
    git -c user.name=hermes-instabox-backup -c user.email=[REDACTED_EMAIL] \
        commit -q -m "Instabox Hermes backup $(date -u +%Y-%m-%d)"
    if ! git push -q origin main; then
        echo "FATAL: push failed"
        exit 1
    fi
    echo "pushed $(git rev-parse --short HEAD)"
fi

TOK=$(grep -m1 '^GITHUB_TOKEN=' /data/home/.hermes/.env | cut -d= -f2-)
curl -s -H "Authorization: Bearer $TOK" "https://api.github.com/repos/$REPO/commits/main" \
  | python3 -c "import sys,json;d=json.load(sys.stdin);print('remote head:',d['sha'][:8],d['commit']['message'])"
