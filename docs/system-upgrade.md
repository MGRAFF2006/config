# System upgrades on Arch

Run `sysup` instead of a bare `yay`.

A plain `yay` upgrade is all-or-nothing. Between 2026-11-05 and 2026-12-04 it
failed repeatedly. Official packages were held back for about two weeks, and
yay reported 689 pending upgrades. The causes were:

- an AUR package needing something the installed system could not provide:
  `python-pypdfium2` needed system PDFium, `ladybird` needed `rustup`, which
  conflicts with the installed `rust` package, and `youtubedownloader` 1.17.2
  needs .NET 11, which conflicts with the repository .NET 10;
- one mirror stalling on one file late in a 2.5 GiB download, which aborted
  the whole transaction;
- a mirrorlist written by hand in July and never refreshed.

## What `sysup` does

`home/.local/bin/sysup`, which `scripts/link-home.sh` links into
`~/.local/bin` on the Arch desktop and laptop:

1. Runs `sudo pacman -Syu` interactively, so you still answer replacement and
   conflict prompts. pacman's messages are in English. If the only problem
   was a failed package download, it reruns `-Syu` up to three times in
   total. Downloaded files stay in the cache, so a retry fetches only what is
   missing. Any other error, including a failed database refresh, stops it.
2. Asks for sudo once more if needed, then upgrades each AUR package from
   `yay -Qua` separately with `yay -S --needed --noconfirm`. yay's default
   answers never remove an installed package, so a conflict fails only that
   package. Failed packages are listed at the end and the command exits 1.
   If the AUR cannot be reached, it says so and stops.
3. Tells you to reboot if the running kernel's modules are gone.

A broken AUR package no longer needs a hold just to unblock everything else.
Decide what to do about each listed package when it suits you, for example
wait for the dependency to reach the repositories, then run `yay -S <name>`.

Limits, the same as with a plain `yay`:

- `IgnorePkg` holds such as [pypdfium2](pypdfium2-hold.md) keep `sysup` from
  selecting a held package. However, yay installs AUR builds with
  `pacman -U`, which ignores `IgnorePkg`. A held AUR package can therefore
  still be upgraded when another AUR package requires a newer version of it.
  A plain `yay` would at least show pacman's final confirmation first;
  `sysup` does not.
- `--noconfirm` also imports an AUR package's PGP keys and keeps make
  dependencies installed; clean those up with `yay -Yc`.
- Only released AUR versions are upgraded. `-git` packages whose upstream has
  new commits need `yay -Syu --devel`.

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
