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
