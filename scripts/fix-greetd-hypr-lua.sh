#!/usr/bin/env bash
# fix-greetd-hypr-lua.sh — DMS greeter: use Hyprland Lua (not deprecated .conf)
# and keep only usable Hyprland sessions in the laptop greeter.
#
# Needs sudo. Idempotent.
# Usage: ~/Documents/config/scripts/fix-greetd-hypr-lua.sh
set -euo pipefail

repo_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
src_dir="$repo_root/system/greetd"

ok()   { printf '[OK]    %s\n' "$*"; }

if [[ ! -f "$src_dir/dms-hypr.lua" || ! -f "$src_dir/config.toml" ]]; then
  printf 'Missing %s/{dms-hypr.lua,config.toml}\n' "$src_dir" >&2
  exit 1
fi

if [[ "${EUID}" -ne 0 ]]; then
  exec sudo bash "$0" "$@"
fi

sessions=/usr/local/share/wayland-sessions
mask="$src_dir/hidden-session.desktop"
if [[ ! -s "$mask" || ! -x /usr/bin/start-hyprland || ! -s /usr/share/wayland-sessions/hyprland.desktop ]]; then
  echo 'Missing session override or Hyprland session' >&2
  exit 1
fi
for entry in plasma hyprland-uwsm; do
  target="$sessions/$entry.desktop"
  if [[ -L "$target" ]] || { [[ -e "$target" ]] && ! cmp -s "$mask" "$target"; }; then
    echo "Preserving existing local session entry $target" >&2
    exit 1
  fi
done

install -d -m 755 /etc/greetd
install -m 644 "$repo_root/home/.config/hypr/dms/expressive.lua" /etc/greetd/dms-appearance.lua
install -m 644 "$src_dir/dms-hypr.lua" /etc/greetd/dms-hypr.lua

if [[ -f /etc/greetd/config.toml ]]; then
  cp -a /etc/greetd/config.toml "/etc/greetd/config.toml.backup-$(date +%Y%m%d-%H%M%S)"
fi
install -m 644 "$src_dir/config.toml" /etc/greetd/config.toml
ok "Installed /etc/greetd/dms-hypr.lua + config.toml (Lua greeter compositor)"

# DMS honors the higher-priority desktop ID in /usr/local/share.
# Keep the package files intact when hiding unavailable sessions.
install -Dm644 "$mask" "$sessions/plasma.desktop"
if ! command -v uwsm >/dev/null 2>&1; then
  install -Dm644 "$mask" "$sessions/hyprland-uwsm.desktop"
elif cmp -s "$mask" "$sessions/hyprland-uwsm.desktop"; then
  rm -- "$sessions/hyprland-uwsm.desktop"
fi

ok "Done. Next greeter start uses Lua (log out or: systemctl restart greetd)"
