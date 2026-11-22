---
name: prevent-secret-leak
description: Prevents credential/secret leaks in git commits across all repos. Installs pre-commit hooks that scan for API keys, passwords, tokens, and blocked credential files before allowing any commit. Use when the user says "stop leaking my shit", "prevent secret leaks", "add security hooks", "protect my credentials", or after any credential-related incident.
---

# Prevent Secret Leak Skill

## Purpose

Prevents credentials, API keys, passwords, tokens, and service-account files from being committed to any git repo, public or private. Installs a pre-commit hook in every repo that **blocks the commit** if secrets are detected.

## What It Scans For

### Secret Patterns (content scan)
| Pattern | Example |
|---|---|
| GitHub tokens | `ghp_`, `gho_`, `ghu_`, `ghs_`, `ghr_`, `ghf_` |
| Stripe live keys | `sk_live_`, `pk_live_` |
| Stripe test keys | `sk_test_`, `pk_test_` |
| AWS access keys | `AKIA...` |
| Private keys | `-----BEGIN * PRIVATE KEY-----` |

### Blocked Filenames (never track)
- `google-indexing-credentials.json`
- `firebase-service-account.json`
- `frank-hermes-key.json`
- `*-credentials.json`
- `*service-account*`
- `*.pem`, `*.p12`, `*.pfx`, `*.key`

## Installation

The hook is already installed in all 9 repos. To reinstall:

```bash
bash C:/Users/<user>/.pi/agent/scripts/prevent-secret-leak.sh --install
```

## How It Works

1. Before every `git commit`, the hook runs automatically
2. It scans all **staged files** (not the whole repo) for secret patterns
3. If any secret is found → **commit is BLOCKED** with a red error message
4. If all clean → commit proceeds normally

## If a Commit Gets Blocked

```bash
# 1. Remove the secret from the file
# 2. Add the file to .gitignore if it's a credential file
# 3. Stage the fix
git add <file>
# 4. Try again
git commit
# 5. If you need to unstage everything:
git reset
```

## If a Secret Was Already Committed

```bash
# 1. Remove the file from tracking (keep locally)
git rm --cached <secret-file>

# 2. Add to .gitignore
echo "<secret-file>" >> .gitignore

# 3. Commit the fix
git add .gitignore
git commit -m "Remove committed secret from tracking"

# 4. Scrub from history (if public repo)
# Use git filter-branch or BFG Repo-Cleaner
# Then force push
```

## Repos Covered

| Repo | Path |
|---|---|
| phantom-byte-website | `C:/Users/<user>/workspace/phantom-byte-website` |
| phantom-byte-landing-page | `C:/Users/<user>/workspace/landing-page` |
| phantom-byte-contact-api | `C:/Users/<user>/phantom-byte-contact-api` |
| phantom-byte-funnels | `C:/Users/<user>/workspace/funnel-pages` |
| phantom-byte-funnels-ready | `C:/Users/<user>/workspace/funnels-ready` |
| phantom-ai | `C:/Users/<user>/phantom-ai` |
| articles-phantom-byte | `C:/Users/<user>/workspace/articles` |
| articles-site-source | `C:/Users/<user>/workspace/articles-site` |
| vincent-sativa-website | `C:/Users/<user>/workspace/vincent-sativa-website` |

## Critical Rules for Pi

1. **BEFORE ANY git add/commit/push**, run the secret scan manually:
   ```bash
   bash C:/Users/<user>/.pi/agent/scripts/prevent-secret-leak.sh
   ```
   Or rely on the pre-commit hook (it runs automatically on `git commit`).

2. **NEVER hardcode credentials in public repos.** If a repo must be public, use environment variables or a `.env` file (added to `.gitignore`).

3. **If a repo contains credentials, make it PRIVATE:**
   ```bash
   curl -s -X PATCH \
     -H "Authorization: token $GITHUB_TOKEN" \
     -H "Content-Type: application/json" \
     -d '{"private": true}' \
     "https://api.github.com/repos/vincentsativa/<repo-name>"
   ```

4. **After any credential incident:**
   - Rotate the leaked credential immediately
   - Scrub it from git history with `git filter-branch` or BFG
   - Force push
   - Make the repo private if it contains any credentials

## Script Location

`C:/Users/<user>/.pi/agent/scripts/prevent-secret-leak.sh`
