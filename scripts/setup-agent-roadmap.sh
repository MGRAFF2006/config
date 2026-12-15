#!/usr/bin/env bash
# Install only the local reader. GitHub remains the record of work.
set -euo pipefail

root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)"
if [[ "$root" != "$(readlink -f "$HOME/Documents/config")" ]]; then
  echo 'Run from the installed config checkout in ~/Documents/config.' >&2
  exit 1
fi
units="${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user"
mkdir -p "$units"
for name in agent-roadmap.service agent-roadmap.timer; do
  source="$root/systemd/user/$name"
  if [[ ! -e "$units/$name" && ! -L "$units/$name" ]]; then
    ln -s "$source" "$units/$name"
  elif [[ ! "$units/$name" -ef "$source" ]]; then
    echo "Preserving conflicting unit $units/$name" >&2
    exit 1
  fi
done
systemctl --user daemon-reload
systemctl --user start agent-roadmap.service
systemctl --user enable --now agent-roadmap.timer
systemctl --user list-timers agent-roadmap.timer --no-pager
