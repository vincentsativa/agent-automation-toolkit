#!/usr/bin/env bash
# ─── Git Public-Push Guard ──────────────────────────────────────────
# Blocks ANY `git push` to a PUBLIC GitHub repository, for every repo,
# automatically. Also blocks pushes when visibility can't be verified.
#
# Why it exists: agent kept creating/pushing backup repos as PUBLIC,
# exposing skills, config and extensions. A promise was not enough, so
# this makes it mechanically impossible.
#
# Install:   bash git-public-push-guard.sh --install
# Uninstall: bash git-public-push-guard.sh --uninstall
# Selftest:  bash git-public-push-guard.sh --test
#
# Escape hatch (deliberate, one-off):  git push --no-verify
# ─────────────────────────────────────────────────────────────────────

set -uo pipefail

HOOK_DIR="$HOME/.githooks"
SELF="$HOOK_DIR/.guard-installed"

# Every hook name we install a chaining dispatcher for (pre-push is special).
CHAIN_HOOKS=(
  applypatch-msg pre-applypatch post-applypatch
  pre-commit pre-merge-commit prepare-commit-msg commit-msg post-commit
  pre-rebase post-checkout post-merge post-rewrite
  pre-auto-gc post-index-change push-to-checkout
  sendemail-validate
)

die() { printf 'error: %s\n' "$*" >&2; exit 1; }

# ── the pre-push hook body (self-contained; no dependency on this script) ──
write_pre_push() {
  cat > "$HOOK_DIR/pre-push" <<'HOOK'
#!/usr/bin/env bash
# Global pre-push guard: refuse pushes to PUBLIC GitHub repos.
# Installed via `git config --global core.hooksPath ~/.githooks`.
# Set GIT_PUSH_GUARD_VERBOSE=1 to see the decision for every push.
set -uo pipefail

remote_name="${1:-}"
remote_url="${2:-}"
verbose="${GIT_PUSH_GUARD_VERBOSE:-}"

allow() { # $1 = reason
  [ -n "$verbose" ] && printf '  guard: allowed (%s)\n' "$1" >&2
  exit 0
}

# 1) core.hooksPath hides repo-local hooks, chain to the repo's own pre-push.
repo_root="$(git rev-parse --show-toplevel 2>/dev/null || true)"
if [ -n "$repo_root" ]; then
  local_hook="$repo_root/.git/hooks/pre-push"
  if [ -x "$local_hook" ]; then
    resolved="$(readlink -f "$local_hook" 2>/dev/null || printf '%s' "$local_hook")"
    case "$resolved" in
      "$HOME/.githooks/"*) : ;;                       # don't recurse into ourselves
      *) cat | "$local_hook" "$remote_name" "$remote_url" || exit $? ;;
    esac
  fi
fi

# 2) Only github.com remotes can be public.
case "$remote_url" in
  *github.com[:/]*) ;;
  *) allow "not a github remote" ;;
esac

slug="$(printf '%s' "$remote_url" | sed -E \
  -e 's#^ssh://git@github\.com/##' \
  -e 's#^https?://([^@/]*@)?github\.com/##' \
  -e 's#^git@github\.com:##' \
  -e 's#\.git$##' \
  -e 's#/+$##')"

case "$slug" in
  */*) ;;
  *) allow "could not parse owner/repo from '$remote_url'" ;;
esac

api="https://api.github.com/repos/${slug}"

probe() { # $1 = anon|auth, $2 = token
  local mode="$1" args
  args=(-s -o /dev/null -w '%{http_code}' -m 15
        -H 'Accept: application/vnd.github+json')
  if [ "$mode" = "auth" ]; then
    args+=(-H "Authorization: Bearer $2")
  fi
  curl "${args[@]}" "$api" 2>/dev/null || printf '000'
}

block_public() {
  cat >&2 <<EOF

  ✗ PUSH BLOCKED, "${slug}" is a PUBLIC GitHub repository.
    Pushing here would expose this content to the whole internet.
    Fix it first:   gh repo edit ${slug} --visibility private
    One-off bypass (be sure):   git push --no-verify
EOF
  exit 1
}

block_unverified() {
  cat >&2 <<EOF

  ✗ PUSH BLOCKED, could not verify visibility of "${slug}" (HTTP $1).
    Refusing to guess: an unverifiable repo is treated as public.
    Check GitHub / your connection, then retry.
    One-off bypass (be sure):   git push --no-verify
EOF
  exit 1
}

# 3) Anonymous probe first: for a public repo this is authoritative and
#    cannot be fooled by a token that lacks access to a private repo.
code="$(probe anon)"

[ "$code" = "200" ] && block_public
[ "$code" = "404" ] && allow "not public (private or not created yet)"

# 4) 000/403/401 etc: retry with a token (rate limits, weird states).
if [ -r "$HOME/.pi/agent/github-token.txt" ]; then
  tok="$(tr -d '\r\n' < "$HOME/.pi/agent/github-token.txt")"
  if [ -n "$tok" ]; then
    code2="$(probe auth "$tok")"
    [ "$code2" = "200" ] && block_public
    [ "$code2" = "404" ] && allow "not public (verified with token)"
    block_unverified "$code2"
  fi
fi

block_unverified "$code"
HOOK
  chmod +x "$HOOK_DIR/pre-push"
}

# ── generic chaining dispatcher for every other hook ──────────────────────
write_chainer() {
  local name="$1"
  cat > "$HOOK_DIR/$name" <<'HOOK'
#!/usr/bin/env bash
# Chaining dispatcher: `core.hooksPath` hides repo-local hooks, so re-run
# the repo's own copy of this hook. Without this, installing the global
# guard would silently disable existing per-repo hooks.
set -uo pipefail

hook_name="$(basename "$0")"
repo_root="$(git rev-parse --show-toplevel 2>/dev/null || true)"
[ -n "$repo_root" ] || exit 0

local_hook="$repo_root/.git/hooks/$hook_name"
[ -x "$local_hook" ] || exit 0

resolved="$(readlink -f "$local_hook" 2>/dev/null || printf '%s' "$local_hook")"
case "$resolved" in
  "$HOME/.githooks/"*) exit 0 ;;            # already ours; don't recurse
esac

exec "$local_hook" "$@"
HOOK
  chmod +x "$HOOK_DIR/$name"
}

do_install() {
  mkdir -p "$HOOK_DIR" || die "cannot create $HOOK_DIR"
  write_pre_push
  for h in "${CHAIN_HOOKS[@]}"; do write_chainer "$h"; done

  # Resolve to a Windows-style path so git (not just bash) can find it.
  local path="$HOOK_DIR"
  if command -v cygpath >/dev/null 2>&1; then
    path="$(cygpath -m "$HOOK_DIR")"
  fi

  git config --global core.hooksPath "$path" || die "git config failed"
  date > "$SELF"

  printf 'installed: global hooks -> %s\n' "$path"
  printf 'hooks: pre-push (guard) + %d chaining dispatchers\n' "${#CHAIN_HOOKS[@]}"
  echo
  echo "VERIFY: git config --global --get core.hooksPath"
  echo "TEST:   bash $0 --test"
}

do_uninstall() {
  git config --global --unset core.hooksPath 2>/dev/null
  rm -rf "$HOOK_DIR"
  echo "uninstalled: core.hooksPath cleared, $HOOK_DIR removed"
}

# ── selftest ──────────────────────────────────────────────────────────────
# The guard is exercised two ways:
#   A) decision logic, by invoking the hook directly with a remote URL
#      (deterministic; covers ssh/https/token/slash/no-github forms)
#   B) end-to-end through real `git push --dry-run`
# SSH end-to-end is impossible without keys, and git contacts the remote
# before running pre-push, so (A) is how URL forms are covered.
# TMP_DIR is deliberately global: the EXIT trap fires after do_test's local
# scope is gone, so a `local tmp` would be unbound under `set -u`.
TMP_DIR=""
do_test() {
  local fails=0 cfg hook tmp
  TMP_DIR="$(mktemp -d)"
  tmp="$TMP_DIR"
  trap 'cd "$HOME" 2>/dev/null; [ -n "${TMP_DIR:-}" ] && rm -rf "$TMP_DIR"' EXIT
  hook="$HOOK_DIR/pre-push"

  echo "selftest:"

  # 1) installed?
  cfg="$(git config --global --get core.hooksPath)"
  if [ "$cfg" = "$HOOK_DIR" ] || [ "$cfg" = "$(cygpath -m "$HOOK_DIR" 2>/dev/null)" ]; then
    echo "  PASS  core.hooksPath is set ($cfg)"
  else
    echo "  FAIL  core.hooksPath is '$cfg', expected $HOOK_DIR, run --install"; fails=1
  fi

  # 2) pre-push guard exists and is executable?
  if [ -x "$hook" ]; then
    echo "  PASS  pre-push guard is installed and executable"
  else
    echo "  FAIL  $hook missing or not executable"; fails=1
  fi

  # ── A) decision logic via direct invocation ─────────────────────────────
  decide() { # $1 = url -> BLOCK | ALLOW
    local out
    out="$(cd "$HOME" && printf '' | "$hook" origin "$1" 2>&1)"
    if printf '%s' "$out" | grep -q 'PUSH BLOCKED'; then printf 'BLOCK'; else printf 'ALLOW'; fi
  }
  expect_url() { # $1 label, $2 url, $3 want
    local got; got="$(decide "$2")"
    if [ "$got" = "$3" ]; then
      printf '  PASS  %-34s -> %s\n' "$1" "$got"
    else
      printf '  FAIL  %-34s -> want %s, got %s\n' "$1" "$3" "$got"; fails=1
    fi
  }

  echo "  -- url decision logic --"
  expect_url "public https"        "https://github.com/vincentsativa/phantom-byte-funnels.git"      BLOCK
  expect_url "public https no .git" "https://github.com/vincentsativa/phantom-byte-funnels"         BLOCK
  expect_url "public trailing slash" "https://github.com/vincentsativa/phantom-byte-funnels/"       BLOCK
  expect_url "public with creds@"  "https://x-access-token:[REDACTED_EMAIL]/vincentsativa/phantom-byte-funnels.git" BLOCK
  expect_url "public ssh scp-form" "[REDACTED_EMAIL]:vincentsativa/phantom-byte-funnels.git"          BLOCK
  expect_url "public ssh:// form"  "ssh://[REDACTED_EMAIL]/vincentsativa/phantom-byte-funnels.git"    BLOCK
  expect_url "private repo"        "https://github.com/vincentsativa/windows-hermes-backup.git"     ALLOW
  expect_url "nonexistent repo"    "https://github.com/vincentsativa/nope-xyz-123-does-not-exist.git" ALLOW
  expect_url "non-github remote"   "https://gitlab.com/someone/somerepo.git"                        ALLOW
  expect_url "empty remote url"    ""                                                               ALLOW

  # ── B) end-to-end through real git push --dry-run ───────────────────────
  make_repo() { # $1 dir, $2 url
    mkdir -p "$1"
    ( cd "$1" && git init -q . && git remote add origin "$2" \
      && printf 'x\n' > f.txt && git add f.txt \
      && git -c user.email=t@t -c user.name=t commit -qm init ) >/dev/null 2>&1
  }

  echo "  -- end-to-end (git push --dry-run) --"
  make_repo "$tmp/pub" "https://github.com/vincentsativa/phantom-byte-funnels.git"
  local out
  out="$(cd "$tmp/pub" && git push --dry-run origin HEAD:refs/heads/selftest 2>&1)"
  if printf '%s' "$out" | grep -q 'PUSH BLOCKED'; then
    echo "  PASS  e2e public push blocked before transfer"
  else
    echo "  FAIL  e2e public push was not blocked"; printf '%s\n' "$out"; fails=1
  fi

  # allow-path: prove the hook actually RAN (verbose) and did not block.
  make_repo "$tmp/priv" "https://github.com/vincentsativa/windows-hermes-backup.git"
  out="$(cd "$tmp/priv" && GIT_PUSH_GUARD_VERBOSE=1 \
        GIT_TERMINAL_PROMPT=0 GIT_ASKPASS=/bin/true \
        git push --dry-run origin HEAD:refs/heads/selftest 2>&1)"
  if printf '%s' "$out" | grep -q 'guard: allowed'; then
    echo "  PASS  e2e private push: guard ran and allowed"
  else
    echo "  FAIL  e2e private push: guard did not run"; printf '%s\n' "$out"; fails=1
  fi
  if printf '%s' "$out" | grep -q 'PUSH BLOCKED'; then
    echo "  FAIL  e2e private push was wrongly blocked"; fails=1
  fi

  # ── C) chaining: repo-local hooks must still fire ───────────────────────
  echo "  -- chaining --"
  printf '#!/bin/sh\necho CHAINED_LOCAL_HOOK_RAN\n' > "$tmp/priv/.git/hooks/pre-commit"
  chmod +x "$tmp/priv/.git/hooks/pre-commit"
  out="$(cd "$tmp/priv" && printf 'y\n' >> f.txt && git add f.txt \
        && git -c user.email=t@t -c user.name=t commit -qm chaintest 2>&1)"
  if printf '%s' "$out" | grep -q CHAINED_LOCAL_HOOK_RAN; then
    echo "  PASS  repo-local pre-commit still runs"
  else
    echo "  FAIL  repo-local pre-commit was bypassed"; fails=1
  fi

  echo
  if [ "$fails" -eq 0 ]; then echo "selftest: ALL PASS"; return 0; fi
  echo "selftest: FAILURES PRESENT"; return 1
}

case "${1:---install}" in
  --install)   do_install ;;
  --uninstall) do_uninstall ;;
  --test)      do_test ;;
  *) die "usage: $0 [--install|--uninstall|--test]" ;;
esac
