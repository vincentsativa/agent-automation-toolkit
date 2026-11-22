#!/bin/bash
# ─── Pre-Commit Secret Leak Prevention Hook ─────────────────────────
# Installed by the prevent-secret-leak skill.
# Scans staged files for credentials before allowing commits.
# If secrets are found, the commit is BLOCKED.
#
# Install:  ln -sf "$(pwd)/prevent-secret-leak.sh" .git/hooks/pre-commit
# Or run:   bash prevent-secret-leak.sh --install
# ─────────────────────────────────────────────────────────────────────

set -euo pipefail

# ── Patterns that should NEVER be in a public repo ──────────────────
SECRET_PATTERNS=(
  'ghp_' 'gho_' 'ghu_' 'ghs_' 'ghr_' 'ghf_'
  'sk_live_' 'pk_live_' 'sk_test_' 'pk_test_'
  'AKIA[0-9A-Z]{16}'
  '-----BEGIN.*PRIVATE KEY-----'
  '-----BEGIN.*EC PRIVATE KEY-----'
  '-----BEGIN.*RSA PRIVATE KEY-----'
  '-----BEGIN.*OPENSSH PRIVATE KEY-----'
)

# ── Files that should NEVER be tracked ──────────────────────────────
BLOCKED_FILENAMES=(
  'google-indexing-credentials.json'
  'firebase-service-account.json'
  'frank-hermes-key.json'
  '*-credentials.json'
  '*service-account*'
  '*.pem'
  '*.p12'
  '*.pfx'
  '*.key'
)

# ── Colors ──────────────────────────────────────────────────────────
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

# ── Install mode ────────────────────────────────────────────────────
if [ "${1:-}" = "--install" ]; then
  echo -e "${YELLOW}Installing pre-commit hook in all repos...${NC}"
  
  REPOS=(
    "C:/Users/<user>/workspace/phantom-byte-website"
    "C:/Users/<user>/workspace/landing-page"
    "C:/Users/<user>/phantom-byte-contact-api"
    "C:/Users/<user>/workspace/funnel-pages"
    "C:/Users/<user>/workspace/funnels-ready"
    "C:/Users/<user>/phantom-ai"
    "C:/Users/<user>/workspace/articles"
    "C:/Users/<user>/workspace/articles-site"
    "C:/Users/<user>/workspace/vincent-sativa-website"
  )
  
  HOOK_SOURCE="$(cd "$(dirname "$0")" && pwd)/prevent-secret-leak.sh"
  
  for repo in "${REPOS[@]}"; do
    if [ -d "$repo/.git" ]; then
      HOOK_DEST="$repo/.git/hooks/pre-commit"
      cp "$HOOK_SOURCE" "$HOOK_DEST"
      chmod +x "$HOOK_DEST"
      echo -e "  ${GREEN}✓${NC} Installed in $(basename "$repo")"
    fi
  done
  
  echo -e "${GREEN}Done!${NC}"
  exit 0
fi

# ── Pre-commit mode ────────────────────────────────────────────────
echo -e "${YELLOW}🔍 Scanning staged files for secrets...${NC}"

# Get list of staged files
STAGED_FILES=$(git diff --cached --name-only)
if [ -z "$STAGED_FILES" ]; then
  exit 0
fi

SECRET_FOUND=false
BLOCKED_FILE_FOUND=false

# Check each staged file
while IFS= read -r file; do
  # Skip deleted files
  if [ ! -f "$file" ]; then
    continue
  fi
  
  # Check for blocked filenames
  for pattern in "${BLOCKED_FILENAMES[@]}"; do
    # shellcheck disable=SC2053
    if [[ "$file" == $pattern ]]; then
      echo -e "  ${RED}🔴 BLOCKED: $file matches blocked pattern '$pattern'${NC}"
      BLOCKED_FILE_FOUND=true
    fi
  done
  
  # Skip binary files
  if [[ "$file" == *.png || "$file" == *.jpg || "$file" == *.jpeg || "$file" == *.gif || "$file" == *.ico ]]; then
    continue
  fi
  
  # Scan file content for secret patterns
  for pattern in "${SECRET_PATTERNS[@]}"; do
    if grep -q "$pattern" "$file" 2>/dev/null; then
      echo -e "  ${RED}🔴 SECRET FOUND in $file: pattern '$pattern' detected${NC}"
      SECRET_FOUND=true
    fi
  done
done <<< "$STAGED_FILES"

# ── Block commit if secrets found ──────────────────────────────────
if [ "$SECRET_FOUND" = true ] || [ "$BLOCKED_FILE_FOUND" = true ]; then
  echo ""
  echo -e "${RED}╔══════════════════════════════════════════════════════════╗${NC}"
  echo -e "${RED}║  ❌ COMMIT BLOCKED, Secrets detected in staged files   ║${NC}"
  echo -e "${RED}╚══════════════════════════════════════════════════════════╝${NC}"
  echo ""
  echo -e "To fix:"
  echo -e "  1. Remove secrets from the flagged files"
  echo -e "  2. Add sensitive files to .gitignore"
  echo -e "  3. Stage the fixes:  ${YELLOW}git add <file>${NC}"
  echo -e "  4. Commit again:     ${YELLOW}git commit${NC}"
  echo ""
  echo -e "To unstage everything:  ${YELLOW}git reset${NC}"
  echo ""
  exit 1
fi

echo -e "${GREEN}✅ Clean, no secrets detected${NC}"
exit 0
