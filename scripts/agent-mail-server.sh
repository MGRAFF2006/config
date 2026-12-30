#!/usr/bin/env bash
set -euo pipefail
profile="$HOME/.thunderbird/agent-central"
runtime="$HOME/.local/share/agent-mail/runtime/thunderbird/thunderbird"
[[ -x $runtime && -f $profile/prefs.js ]] || { echo 'Central Thunderbird runtime or enrolled profile is missing.' >&2; exit 1; }
# Nobody can see this client's windows, so its log must say which server a sign-in
# waits for and why one fails. Lower levels of the sign-in log would contain tokens,
# and the calendar debug log contains events.
while read -r setting; do
    grep -Fqx -- "$setting" "$profile/user.js" 2>/dev/null || printf '%s\n' "$setting" >> "$profile/user.js"
done <<'SETTINGS'
user_pref("mail.asyncprompter.loglevel", "Debug");
user_pref("mailnews.oauth.loglevel", "Warn");
user_pref("calendar.debug.log", false);
user_pref("calendar.debug.log.verbose", false);
user_pref("devtools.console.stdout.chrome", true);
SETTINGS
# Keep account names out of the journal.
exec > >(exec sed -u -E '/mail\.asyncprompter/ {
    s#((https?|oauth)://[A-Za-z0-9.-]+).*#\1#
    s#://[^/ ]*@#://#
}
s#[A-Za-z0-9._%+-]+(@|%40)[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)+#[account]#g') 2>&1
# Xvfb owns its own private display and X authority; never use a human display.
exec xvfb-run -a -s '-screen 0 1440x900x24 -nolisten tcp' \
    dbus-run-session -- "$runtime" --no-remote --profile "$profile"
