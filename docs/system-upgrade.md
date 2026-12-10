# System upgrades on Arch

Upgrade with a plain `yay`. When an AUR package fails, the official packages
from the same run are already installed; fix that package and run `yay` again.

Common AUR failures and their fixes:

- A library changed its soname, and an AUR package still links the old one
  (for example `python-dlib-git` and libjxl, which breaks face unlock):
  `yay -S --rebuild <name>`.
- An AUR package needs a runtime that the repositories do not have yet (for
  example `youtubedownloader` 1.17.2 and .NET 11): install the AUR `-bin`
  provider, or wait until the repositories ship it.
- `IgnorePkg` holds, such as [pypdfium2](pypdfium2-hold.md), keep yay from
  selecting a package for upgrade.

Stay at the terminal until the run ends: yay asks for sudo again before
installing the AUR packages, and that prompt times out.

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
