# Setup and maintenance

## Fast config deployment

From an existing checkout, on a machine whose packages are already installed:

```bash
cd ~/Documents/config
bash scripts/link-home.sh laptop --dry-run
bash scripts/link-home.sh laptop
bash scripts/link-home.sh laptop --check
```

Use `desktop` for the other workstation. With no machine argument the linker
uses `MACHINE_TYPE` or the live Tailscale identity (including `homelab-dev`); it never guesses from the
local hostname. It accepts `CONFIG_LINK_HOME` for an isolated destination.
Correct links are left alone. Replaced files, directories, and symlinks go to
`~/.local/share/config-link-backups/<timestamp>-<unique suffix>/`, retaining their
relative paths. To restore one, remove its new link and move that backup back
to the same path. Backups are created only when something is replaced.

This is the quick path: no downloads, upgrades, service activation, MIME-default
changes, or Git pulls. Managed SSH includes are added with a backup while local
keys and custom host entries are retained. A linked SSH config needs its includes
managed in its own source. Run `systemctl --user daemon-reload` after changing unit
files. Enable optional services deliberately; linking a unit does not enable it.
For the existing laptop lid behavior, that command is
`systemctl --user enable laptop-lid-awake.service`.

## Fresh workstation setup

Start with a working Arch installation, networking, a normal user, and sudo.
Disk layout, bootloader installation, encryption, and restoring secrets remain
outside this installer.

Install Git to clone the repository and Python to preview SSH changes.
Both the dry run and the installation need Python before package setup begins.
The package lists also need the `[multilib]` repository, which a new Arch
installation leaves commented out in `/etc/pacman.conf`.

```bash
sudo pacman -Syu --needed git python
git clone https://github.com/MGRAFF2006/config ~/Documents/config
cd ~/Documents/config
bash scripts/install.sh laptop --dry-run
bash scripts/install.sh laptop
```

Use `desktop` for DWM. The installer performs a full Arch upgrade, installs
common and machine packages, bootstraps yay if needed, installs AUR packages,
links configs, and enables workstation services. A package failure stops the
run; fixing it and rerunning is supported. `--skip-aur` installs only official
packages and links config; AUR applications must then be installed separately.
The installer uses its own checkout without pulling or changing branches.
AUR compilation and application downloads determine fresh-install speed.
Use tmux for these longer runs, for example `tmux new -s config-install`.

On the laptop this installs the Hyprland and DMS packages but no login screen, so
a fresh machine boots to a text login. Follow [the Hyprland guide](hyprland-dms.md)
to add the greeter and PAM files and enable greetd. On the desktop, Hyprland is optional. Debian `homelab-dev` uses
`scripts/setup-homelab-dev.sh`, not the Arch workstation installer.
For a fast headless config update, run `bash scripts/link-home.sh homelab-dev`;
`--dry-run` and `--check` work there too.

## Manual Steps After Install

1. **Syncthing**: Visit `http://localhost:8384`, add the other machine's device ID
2. **Neovim**: Run `nvim` — lazy.nvim auto-installs plugins on first launch. Run `:Lazy sync` if an existing install reports an nvim-treesitter error after an update
3. **Docker**: Log out and back in for group membership to take effect
4. **Fonts**: The machine package lists install MesloLGS Nerd Font (laptop) or JetBrainsMono Nerd Font (desktop)
5. **DWM** (desktop only): Build from `~/dwm/` or clone from `git.suckless.org/dwm`
6. **Agent skills**: Run `bash scripts/install-agent-kit.sh --check` and verify skills in a new session

## Validation and maintenance

```bash
python3 scripts/check-config.py
bash scripts/audit-system.sh laptop
```

The check requires Python 3.11+, Bash, shellcheck, Git, SSH, rsync, and tmux.
It validates shell/Python syntax, JSON/TOML, package list formatting, shellcheck,
and deployment into temporary homes for both workstation and the headless profiles.
It tests SSH settings, Bluetooth system-file backups, DMS initialization, package
journaling and rollback, repeated runs, previews, and package-failure handling. It does
not validate PAM behavior, display sessions, remote hosts, or package availability.

`python3 scripts/check-package-availability.py` looks up every listed Arch package
in the current repositories and the AUR. It needs a network connection, runs on any
machine and installs nothing. Run it before a fresh setup and after editing the lists.

[GitHub Actions](../.github/workflows/validate.yml) runs the same check on relevant
pushes and pull requests, or manually. It uses a hosted runner and read-only
repository permissions; it needs no machine credentials or homelab connection.
It becomes active when the workflow is committed and pushed.
See [GitHub's workflow reference](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax)
for the triggers and permission model.

The audit writes ignored reports under `reports/<machine>/`: installed packages,
enabled services, missing desired packages, explicit packages outside the
profiles, and link drift. Review `unlisted.txt` before deciding whether software
belongs in a package profile; it is never a removal list. Installed names may
also differ from selected providers, such as `nodejs-lts-*` versus `nodejs`.

To see how far the machines have moved away from this repository, run:

```bash
python3 scripts/drift-report.py            # laptop, desktop and homelab-dev
python3 scripts/drift-report.py laptop
```

It lists missing commits, commits on no remote, stashes, files that differ from
master, broken links and missing packages. It only reads, and reaches other
machines over SSH by their name. It runs a machine's own linker check only if
that linker matches a published version, because old ones ignore `--check`.
It exits 1 when it finds drift and 2 when something could not be checked.

For everyday changes: edit the repo, run the check, preview and apply links,
verify the affected app, then commit and push the reviewed change. Fetch and
integrate it in the other host's independent checkout, preserving any local
edits, then rerun its linker if new paths were added. Config and agent-kit
edits no longer propagate through Syncthing. No automatic deployment workflow
is needed.

## Syncthing folders

Syncthing carries personal Documents, Downloads, Pictures, Music, Videos and
Calibre Library between the workstations. Software under `~/Projects` and this
config repository use Git. Commit and push reviewed changes, then fetch/integrate
them on another machine; dirty work, credentials and runtime data stay local.

Preview or apply the scope migration while Syncthing is running:

```bash
python3 scripts/configure-personal-sync.py
python3 scripts/configure-personal-sync.py --apply
```

The setup removes existing software-folder registrations without deleting or
moving their files. It excludes known software checkouts inside Documents and
generated caches while preserving personal notes, coursework, creative source
files and each device's existing ignore rules. Policy lives in
`syncthing/personal-files.json`. Run this setup on each device: ignore rules are
device-local. It preserves existing personal-folder sharing; it does not create
new shares or connect new devices. A protected local backup and exact restore
command are printed before changes. See [scope and recovery](personal-sync.md).

`~/.config/nvim/` and `~/.config/alacritty/` are links into the Git checkout,
not separate Syncthing folders. Do not sync those symlinked paths separately.

## Agent kit

`agent/` holds my instructions and skills for coding agents, plus the
[Fleet documentation](../agent/fleet/README.md) for managing the machines.

Run `bash scripts/install-agent-kit.sh` to install only this part;
`--dry-run` previews changes and `--check` verifies the links. Every tool reads
the same `agent/AGENTS.md`. The full `link-home.sh` includes this step.
Authentication, application state and chats stay on each machine.

Machines enrolled in [kit updates](agent-kit-updates.md) follow the
`agent-kit/approved` branch, not master.
