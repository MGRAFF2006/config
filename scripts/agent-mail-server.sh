#!/usr/bin/env bash
set -euo pipefail
profile="$HOME/.thunderbird/agent-central"
runtime="$HOME/.local/share/agent-mail/runtime/thunderbird/thunderbird"
[[ -x $runtime && -f $profile/prefs.js ]] || { echo 'Central Thunderbird runtime or enrolled profile is missing.' >&2; exit 1; }
# Log which server a sign-in window belongs to, since nobody can see the window.
# The filter keeps account names out of the journal.
setting='user_pref("mail.asyncprompter.loglevel", "Debug");'
grep -Fqx -- "$setting" "$profile/user.js" 2>/dev/null || printf '%s\n' "$setting" >> "$profile/user.js"
exec > >(exec sed -u -E '/mail\.asyncprompter/ {
    s#((https?|oauth)://[A-Za-z0-9.-]+).*#\1#
    s#://[^/ ]*@#://#
    s#[^ ]+@[^ ]+#[account]#g
}') 2>&1
# Xvfb owns its own private display and X authority; never use a human display.
exec xvfb-run -a -s '-screen 0 1440x900x24 -nolisten tcp' \
    dbus-run-session -- "$runtime" --no-remote --profile "$profile"
