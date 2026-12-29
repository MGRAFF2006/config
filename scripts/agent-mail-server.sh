#!/usr/bin/env bash
set -euo pipefail
profile="$HOME/.thunderbird/agent-central"
runtime="$HOME/.local/share/agent-mail/runtime/thunderbird/thunderbird"
[[ -x $runtime && -f $profile/prefs.js ]] || { echo 'Central Thunderbird runtime or enrolled profile is missing.' >&2; exit 1; }
# Xvfb owns its own private display and X authority; never use a human display.
exec xvfb-run -a -s '-screen 0 1440x900x24 -nolisten tcp' \
    dbus-run-session -- "$runtime" --no-remote --profile "$profile"
