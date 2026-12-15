# Private project roadmap

Open `~/.local/state/agent-roadmap/roadmap.html` on homelab-dev. Filter by
repository, title or number. Open an item to see its current GitHub record.
The file contains private titles and links. Keep it out of Git and public
reports. Reload an open page to see the next snapshot.

The [agent instructions](../agent/workflows/development.md#roadmap) put the
lead in charge of keeping issues and PRs current as decisions happen. The
local reader uses the active GitHub CLI account and never writes to GitHub.
It covers accessible, non-archived repositories owned by that account,
excluding forks. It does not need GitHub Projects permissions.

## Reading the board

- **Now** shows open PRs including drafts, issues linked by open PRs that
  would close them, and explicitly active issues. A linked PR and issue are
  separate records. Freshness uses the latest update on the issue or up
  to ten open closing PRs.
- **Next** is reserved for explicitly planned work. An empty section is fine.
- **Later** holds other open issues, including unscheduled ideas.
- **Recently finished** shows merged PRs and issues closed as completed in
  the past 30 days. It does not claim that a change was deployed.
- **Stale** shows work in Now or Next with no activity for at least 14 days.
  It is set aside by default. This flag never closes or reprioritizes anything.
- **Blocked** includes requested changes on PRs and explicit issue blockers.
  The roadmap does not replace CI, deployment or PR monitoring.
- **Check status** surfaces conflicting stage markers, including issues still
  marked Next or Later while a closing PR is open. Check the linked records
  before editing them. This filter also includes stale records.

Use a separate line in the issue description for `Roadmap: Now`, `Roadmap: Next`
or `Roadmap: Later`. Use a second line `Roadmap: Blocked` when needed. Existing
`roadmap:now`, `roadmap:next`, `roadmap:later` and `roadmap:blocked` labels also
work. No label setup is required. An open closing PR takes precedence over
planning markers. Active work wins over Next when signals disagree.
The reader also recognizes the labels `in progress`, `next`, `blocked` and
`status: blocked`. It does not infer a commitment from the title or assignee.

## Install and operate

Use the installed config checkout with the shared HTML report kit, Python
3.11+, time zone data, a signed-in `gh` and a running systemd user manager.
Install once on the host that should refresh the snapshot.

```sh
cd ~/Documents/config
bash scripts/setup-agent-roadmap.sh
```

The user timer refreshes at the hour and half hour while the user manager
runs. For an immediate update run `systemctl --user start agent-roadmap.service`.
A manual `python3 scripts/agent-roadmap.py` also works without systemd.
Generation is serialized and an atomic replacement preserves the previous
snapshot on failure. Check the timestamp, the timer with
`systemctl --user list-timers agent-roadmap.timer` and the last refresh with
`journalctl --user -u agent-roadmap.service -n 12`. The report warns when the
loaded copy is over an hour old. To stop refreshes, run
`systemctl --user disable --now agent-roadmap.timer`.

Run `python3 scripts/check-agent-roadmap.py` for offline regression tests.
