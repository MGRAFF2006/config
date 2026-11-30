#!/usr/bin/env bash
# Remove stale T3 Git worktrees without losing work.
#
# Usage: prune-stale-worktrees.sh [--apply] [--days N] [--project NAME]
#
# Default is a dry run. A worktree is stale when its directory was not modified
# for N days (default 7) and no running process uses it as working directory or
# names it on its command line. Before removal, uncommitted tracked changes and
# untracked non-ignored files are archived, and detached HEADs with unpushed
# commits are kept as refs/archive/<worktree> in the main repository. Branches
# are never deleted. Non-Git directories are reported and left alone.
set -euo pipefail

apply=false
days=7
project='*'
while [ $# -gt 0 ]; do
  case "$1" in
    --apply) apply=true ;;
    --days) days="$2"; shift ;;
    --project) project="$2"; shift ;;
    *) echo "unknown argument: $1" >&2; exit 2 ;;
  esac
  shift
done

root="$HOME/.t3/worktrees"
if [ -d /srv/development ] && [ -w /srv/development/worktree-archive ]; then
  archive_root=/srv/development/worktree-archive
else
  archive_root="$HOME/.local/state/worktree-archive"
fi
archive="$archive_root/$(date +%F)"

in_use=$(
  for p in /proc/[0-9]*; do
    readlink "$p/cwd" 2>/dev/null || true
    tr '\0' ' ' 2>/dev/null <"$p/cmdline" || true
    echo
  done | grep -o "$root/[^/ ]*/[^/ ]*" | sort -u || true
)

now=$(date +%s)
for dir in "$root"/$project/*/; do
  dir="${dir%/}"
  [ -d "$dir" ] || continue
  name="$(basename "$(dirname "$dir")")/$(basename "$dir")"
  age=$(( (now - $(stat -c %Y "$dir")) / 86400 ))

  if [ "$age" -lt "$days" ]; then echo "keep   recent ($age d)  $name"; continue; fi
  if grep -qxF "$dir" <<<"$in_use"; then echo "keep   in use        $name"; continue; fi
  if ! git -C "$dir" rev-parse --is-inside-work-tree >/dev/null 2>&1; then
    echo "skip   not a worktree $name"; continue
  fi

  main=$(cd "$dir" && cd "$(git rev-parse --git-common-dir)/.." && pwd)
  head=$(git -C "$dir" rev-parse HEAD)
  branch=$(git -C "$dir" symbolic-ref -q --short HEAD || echo DETACHED)
  dirty=$(git -C "$dir" status --porcelain | wc -l)
  unpushed=$(git -C "$dir" rev-list --count HEAD --not --remotes)
  echo "prune  ($age d) $name branch=$branch dirty=$dirty unpushed=$unpushed"
  $apply || continue

  if [ "$branch" = DETACHED ] && [ "$unpushed" -gt 0 ]; then
    git -C "$main" update-ref "refs/archive/$(basename "$dir")" "$head"
  fi
  if [ "$dirty" -gt 0 ]; then
    dest="$archive/$name"
    mkdir -p "$dest"
    { echo "branch=$branch"; echo "head=$head"; git -C "$dir" status --porcelain; } >"$dest/info.txt"
    git -C "$dir" diff HEAD --binary >"$dest/tracked.patch"
    if ! (cd "$dir" && git ls-files -o --exclude-standard -z | tar --null -T - -czf "$dest/untracked.tgz"); then
      echo "       archive failed; kept $name" >&2
      continue
    fi
    echo "       archived to $dest"
  fi
  git -C "$main" worktree remove --force "$dir" || echo "       remove failed; kept $name" >&2
done

if $apply; then
  echo "Restore: git worktree add <path> <branch|head>, then git apply tracked.patch"
  echo "and tar -xzf untracked.tgz inside it."
else
  echo "Dry run. Re-run with --apply to remove the worktrees marked prune."
fi
