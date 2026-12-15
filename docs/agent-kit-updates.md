# Approved kit updates

Only advance the `agent-kit/approved` branch on origin to reviewed releases.
Use a normal fast-forward push. To roll back, publish a new commit reverting
the change. An operator must reconcile any history rewrite.

## Enroll an existing installation

First reconcile the machine with the approved revision. Keep a recoverable
copy of local work and verify the source files, permissions and installed
links. Use the existing Git checkout in `~/Documents/config` and the normal
user account. The update service needs noninteractive read access to origin.
Run these commands after confirming the approved commit is available locally.
Set `revision` to its full commit ID.

```bash
cd ~/Documents/config
mkdir -p ~/.local/state/agent-kit
printf '%s\n' "$revision" > ~/.local/state/agent-kit/approved-revision
python3 -B scripts/update-agent-kit.py --check
systemctl --user link "$PWD"/systemd/user/agent-kit-update.{service,timer}
systemctl --user daemon-reload
systemctl --user enable --now agent-kit-update.timer
```

The user timer checks on startup and hourly. An offline machine catches
up on the next successful run. No power settings or login sessions change.
Restart active agent sessions to discover new instructions and skills.

## Verify or recover

Use `systemctl --user status agent-kit-update.service` and
`journalctl --user -u agent-kit-update.service` for the latest result.
The helper fetches the approved branch into a dedicated local ref. It
compares tracked kit contents and executable bits against the installed
and target revisions before applying files. The exact scope is in
[scripts/update-agent-kit.py](../scripts/update-agent-kit.py). Machine records,
unrelated files, the checked-out branch and normal Git index are left alone.
Updated files can show up in the working diff when its branch differs.
Use a separate worktree for development.

A conflicting edit stops the update. Preserve it and reconcile the path
with either recorded revision. Interrupted installs can leave a mix of
versions. Keep the pending revision file and rerun
`systemctl --user start agent-kit-update.service` to finish that release.
The marker advances only when the managed files match and installer checks
pass. Inspect provider discovery separately. If a release changes the units,
run `systemctl --user daemon-reload` and restart the timer. Pause automatic
checks with `systemctl --user disable --now agent-kit-update.timer`.

Run `python3 -B scripts/check-agent-kit-update.py` for a disposable upgrade
exercise using only a local Git remote.
