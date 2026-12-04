# System upgrades on Arch

Run `sysup` instead of a bare `yay`.

A plain `yay` upgrade is all-or-nothing. Between 2026-11-05 and 2026-12-04 it
failed repeatedly, and the official packages were held back for about two
weeks (689 pending upgrades). The causes were:

- an AUR package needing something the Arch repositories do not ship yet:
  `python-pypdfium2` needed system PDFium, `ladybird` needed `rustup`, and
  `youtubedownloader` 1.17.2 needs .NET 11;
- one mirror stalling on one file late in a 2.5 GiB download, which aborted
  the whole transaction;
- a mirrorlist written by hand in July and never refreshed.

## What `sysup` does

`home/.local/bin/sysup`, which `scripts/link-home.sh` links into
`~/.local/bin` on the Arch desktop and laptop:

1. Runs `sudo pacman -Syu` interactively, so you still answer replacement and
   conflict prompts. If the only problem was a failed download, it retries up
   to three times. Downloaded files stay in the cache, so a retry fetches
   only what is missing. Any other error stops it.
2. Upgrades each AUR package from `yay -Qua` separately with
   `yay -S --needed --noconfirm`. yay's default answers never remove an
   installed package, so a conflict fails only that package. Failed packages
   are listed at the end and the command exits 1.
3. Tells you to reboot if the running kernel's modules are gone.

`IgnorePkg` holds such as [pypdfium2](pypdfium2-hold.md) still apply. A
broken AUR package no longer needs a hold just to unblock everything else.
Decide what to do about each listed package when it suits you, for example
wait for the dependency to reach the repositories, then run `yay -S <name>`.

## Mirrors

`system/reflector/reflector.conf` keeps the 10 fastest German HTTPS mirrors
that synced within the last 12 hours. Install it and enable the weekly timer:

```bash
sudo install -m 644 system/reflector/reflector.conf /etc/xdg/reflector/reflector.conf
sudo systemctl enable --now reflector.timer
sudo systemctl start reflector.service   # refresh now
```

reflector backs up nothing. Use `/etc/pacman.d/mirrorlist.pacnew` or the
[mirrorlist generator](https://archlinux.org/mirrorlist/) to start over.
