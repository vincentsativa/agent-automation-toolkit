#!/usr/bin/env bash
# ─── Safe `gh repo create` wrapper ──────────────────────────────────
# ALWAYS creates the repo as PRIVATE. Refuses any attempt to create a
# public/internal repo. Pair this with git-public-push-guard.sh, which
# blocks pushes to public repos (that guard catches pushes; this catches
# creation, which is where the exposure originally started).
#
# Use it exactly like `gh repo create`:
#   safe-repo-create.sh my-backup --source=. --push
#
# Or with the full name:
#   safe-repo-create.sh vincentsativa/my-backup --source=. --push
# ─────────────────────────────────────────────────────────────────────

set -uo pipefail

die() { printf 'safe-repo-create: %s\n' "$*" >&2; exit 1; }

[ "$#" -gt 0 ] || die "usage: $0 <name> [gh repo create args...]"

args=()
for a in "$@"; do
  case "$a" in
    --public|--internal)
      die "refused: '$a' is not allowed. Repos are created PRIVATE here on purpose." ;;
    --private)
      : ;;                                   # already there; we re-add below
    *)
      args+=("$a") ;;
  esac
done

[ "${#args[@]}" -gt 0 ] || die "no repository name given"

printf 'safe-repo-create: creating as PRIVATE -> gh repo create --private %s\n' "${args[*]}" >&2
exec gh repo create --private "${args[@]}"
