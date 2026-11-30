#!/usr/bin/env bash
# Remove stale T3 Git worktrees without losing work.
#
# Usage: prune-stale-worktrees.sh [--apply] [--days N] [--project NAME]
#
# Default is a dry run. A worktree is stale when no file outside dependency and
# build directories changed and Git recorded no HEAD movement for N days
# (default 7), and no process or running container uses it. Worktrees with
# submodules are skipped. Before removal, the script archives uncommitted
# changes, untracked files and ignored files outside dependency and build
# directories, and keeps a detached HEAD with unpushed commits as
# refs/archive/<worktree>. Branches are never deleted.
set -uo pipefail
umask 077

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

# Rebuildable directories: ignored for staleness and not archived.
caches=(node_modules .next .nuxt .turbo .cache .venv venv __pycache__ dist build target obj bin coverage .pnpm-store)

if ! [[ $days =~ ^[0-9]+$ ]]; then echo "--days needs a whole number" >&2; exit 2; fi
root=$(realpath -e "$HOME/.t3/worktrees") || { echo "no ~/.t3/worktrees" >&2; exit 1; }
if [ -w /srv/development/worktree-archive ]; then
  archive_root=/srv/development/worktree-archive
else
  archive_root="$HOME/.local/state/worktree-archive"
fi
archive="$archive_root/$(date +%F)"
since=$(date -d "$days days ago" +%FT%T) || exit 1

# Paths in use: process working directories, process arguments (one per line)
# and bind mounts of running containers.
uses=$(
  for p in /proc/[0-9]*; do
    readlink "$p/cwd" 2>/dev/null
    tr '\0' '\n' 2>/dev/null <"$p/cmdline"
    echo
  done
  if command -v docker >/dev/null; then
    docker ps -q 2>/dev/null | xargs -r docker inspect \
      --format '{{range .Mounts}}{{println .Source}}{{end}}' 2>/dev/null
  fi
)

in_use() {
  awk -v d="$1" '
    $0 == d || index($0, d "/") == 1 || index($0, "=" d "/") || substr($0, length($0) - length(d)) == "=" d { found = 1 }
    END { exit !found }' <<<"$uses"
}

recently_changed() {
  local dir=$1 admin
  admin=$(git -C "$dir" rev-parse --absolute-git-dir) || return 0
  if [ -n "$(find "$admin/logs/HEAD" -newermt "$since" 2>/dev/null)" ]; then return 0; fi
  local prune=() c
  for c in "${caches[@]}" .git; do prune+=(-name "$c" -o); done
  [ -n "$(find "$dir" \( "${prune[@]}" -false \) -prune -o -newermt "$since" -print -quit 2>/dev/null)" ]
}

archive_dirty() {
  local dir=$1 dest=$2 branch=$3 head=$4 c
  local exclude=()
  for c in "${caches[@]}"; do exclude+=(--exclude="$c"); done
  mkdir -p "$dest" &&
    { echo "branch=$branch"; echo "head=$head"; git -C "$dir" status --porcelain --ignored; } >"$dest/info.txt" &&
    git -C "$dir" diff HEAD --binary >"$dest/tracked.patch" &&
    (cd "$dir" && git ls-files -o --exclude-standard -z | tar --null -T - -czf "$dest/untracked.tgz") &&
    (cd "$dir" && git ls-files -o -i --exclude-standard --directory -z |
      tar "${exclude[@]}" --null -T - -czf "$dest/ignored.tgz")
}

prune_one() {
  local dir=$1 name=$2 head branch dirty unpushed
  if [ -e "$dir/.gitmodules" ]; then echo "keep   submodules    $name"; return; fi
  if recently_changed "$dir"; then echo "keep   recent        $name"; return; fi
  if in_use "$dir"; then echo "keep   in use        $name"; return; fi

  if [ -n "$(find "$dir" ! -user "$(id -u)" -print -quit 2>/dev/null)" ]; then
    # git worktree remove would stop halfway; usually container-written files.
    echo "keep   foreign-owned files, check and remove with sudo: $name"; return
  fi
  head=$(git -C "$dir" rev-parse --verify -q HEAD) || { echo "keep   no commit     $name"; return; }
  branch=$(git -C "$dir" symbolic-ref -q --short HEAD || echo DETACHED)
  dirty=$(git -C "$dir" status --porcelain --untracked-files=all --ignore-submodules=none | wc -l)
  unpushed=$(git -C "$dir" rev-list --count HEAD --not --remotes) || return 1
  echo "prune  $name branch=$branch dirty=$dirty unpushed=$unpushed"
  $apply || return 0

  if [ "$branch" = DETACHED ] && [ "$unpushed" -gt 0 ]; then
    git -C "$dir" update-ref "refs/archive/$(basename "$dir")" "$head" || return 1
    echo "       kept HEAD as refs/archive/$(basename "$dir")"
  fi
  # Archive every worktree: ignored files such as .env do not count as dirty.
  archive_dirty "$dir" "$archive/$name" "$branch" "$head" || return 1
  echo "       archived to $archive/$name"
  git -C "$dir" worktree remove --force "$dir"
}

for dir in "$root"/$project/*/; do
  dir="${dir%/}"
  [ -d "$dir" ] || continue
  name="$(basename "$(dirname "$dir")")/$(basename "$dir")"
  if [ "$(git -C "$dir" rev-parse --show-toplevel 2>/dev/null)" != "$dir" ]; then
    echo "skip   not a worktree $name"; continue
  fi
  prune_one "$dir" "$name" || echo "       failed; kept $name" >&2
done

if $apply; then
  echo "Restore: git worktree add <path> <branch|head>, then git apply tracked.patch"
  echo "and tar -xzf untracked.tgz / ignored.tgz inside it. Archives: $archive"
else
  echo "Dry run. Re-run with --apply to remove the worktrees marked prune."
fi
