# System upgrades on Arch

Upgrade with a plain `yay`. An AUR failure can stop the run before pacman has
installed the official packages, so check whether that transaction finished. If
it did not, upgrade the official packages on their own with `sudo pacman -Syu`
or skip the failing package with `yay -Syu --ignore=<name>`, then fix it and
run `yay` again.

Common AUR failures and their fixes:

- A library changed its soname, and an AUR package still links the old one
  (for example `python-dlib-git` and libjxl, which breaks face unlock):
  `yay -S --rebuild <name>`.
- An AUR package needs a runtime that the repositories do not have yet (for
  example `youtubedownloader` 1.17.2 and .NET 11): install the AUR `-bin`
  provider, or wait until the repositories ship it.
- `IgnorePkg` holds, such as [pypdfium2](pypdfium2-hold.md), keep yay from
  selecting a package for upgrade. yay installs AUR builds with `pacman -U`,
  which ignores `IgnorePkg`, so a held AUR package can still be upgraded when
  another AUR package requires a newer version of it.

Stay at the terminal until the run ends: if the sudo credentials expire during
long AUR builds, yay asks for the password again before installing them.

Homes linked before `sysup` was removed may still have a dangling
`~/.local/bin/sysup` symlink; delete it with `rm ~/.local/bin/sysup`.

## topgrade

`topgrade` (AUR `topgrade-bin`) runs the same `yay` upgrade and then updates
Flatpak, rustup, VS Code extensions, Neovim plugins (`Lazy! sync`, which also
removes plugins no longer in the config), global npm packages (including the
Codex CLI and `t3` in `~/.npm-global`), gh extensions, Claude Code and its
plugin marketplaces, DMS plugins and a few smaller tools. `home/.config/topgrade.toml` configures it:

- It asks for sudo at the start (howdy may check your face) and refreshes the
  cached credential every 4 minutes (`pre_sudo`, `sudo_loop`). This usually
  avoids a second prompt before the AUR install, but a shorter sudo timeout,
  a suspend or a different terminal can still ask again. Until the run ends, and up to the sudo timeout
  after it, anything started from that terminal can use sudo without a
  password: AUR build scripts, npm install scripts, plugin build hooks, and
  anyone at the unlocked computer.
- DMS plugin failures are ignored: the plugins linked from this repository
  have no git checkout, so `dms plugins update --all` always reports them as
  failed while the registry plugins still update.
- It skips steps that would surprise you: its self-update (yay updates the
  package), `pacdiff` on every run (it would offer to overwrite configs such as
  `/etc/pam.d/sudo` with their `.pacnew`), pulling `~/Documents/config`,
  Docker images, Ollama models, the OpenCode build that T3's NPU provider uses,
  and `sudo vcpkg upgrade`.

Run `topgrade --dry-run` to see what a run would do. The AUR advice above
applies when its system step fails.

## Mirrors

`system/reflector/reflector.conf` takes the 20 most recently synced German
HTTPS mirrors (synced within the last 12 hours), rates their speed and keeps
the 10 fastest. Install it and enable the weekly timer:

```bash
sudo install -m 644 system/reflector/reflector.conf /etc/xdg/reflector/reflector.conf
sudo systemctl enable --now reflector.timer
sudo systemctl start reflector.service   # refresh now
```

reflector backs up nothing. Use `/etc/pacman.d/mirrorlist.pacnew` or the
[mirrorlist generator](https://archlinux.org/mirrorlist/) to start over.
