# What is covered and what is missing

Reviewed 2026-10-02.

The repo is a practical home for curated configuration and the agent kit.
It is not yet a complete backup or a one-command reconstruction of either host.

| Area | Coverage / next step |
| --- | --- |
| Shell, editor, terminal, agent kit | Deployable with the linker; Nord provides an Alacritty fallback before DMS generates its theme. |
| Workstation packages | Official/AUR lists corrected; Tailscale, printing, Moonlight, npm and terminal fonts included. AusweisApp now uses the [official package](https://archlinux.org/packages/extra/x86_64/ausweisapp/). Legacy Synergy needs a separately reviewed source. |
| Hyprland/DMS | Config, custom theme, plugin and helpers included. Curated defaults and plugin layout are initialized on first setup; existing theme preferences survive reruns; output rules describe the laptop and Wacom displays and are not a desktop display profile. |
| DWM / Rofi | `~/.xinitrc` depends on the external `~/dwm` checkout, its display/wallpaper/idle/suspend scripts and local picom config. Stored Rofi config references missing `rofi-*.sh` helpers and a missing powermenu theme. Capture those sources before calling desktop restore complete. |
| Application settings | Browser preferences included. Generated GTK palettes and DMS runtime settings stay local; stored GTK files are snapshots. KDE shortcuts, academic tools/TeX, and creative-app presets are not fully captured. The laptop profile now targets the verified AMD GPU, and `packages/study.txt` captures its optional academic/TeX tools. Add only settings you intentionally want to restore, and optional package lists for heavy workloads. |
| SSH / services | The linker installs SSH includes and the T3 PATH drop-in. T3 owns its generated base unit: with its CLI installed, run `t3 service install`, then reload user units. Provider logins and pairing remain local. |
| System changes | PAM/greeter have focused scripts. Install the stored Bluetooth workaround with `bash scripts/install-bluetooth-config.sh`; `--dry-run`/`--check` are supported, and existing system files are backed up. It does not reload hardware or reboot. Network profiles, firewall rules, backups and boot setup need separate review. |
| AUR build recipes | Recipe files are tracked directly by the parent repo; existing nested Git metadata stays local. No gitlinks or submodules are needed in a fresh clone. Optional GPU builds remain separate and require an online desktop; they were not rebuilt during this review. |
| Version control | The deployment sources, agent kit, tests and AUR recipes are versioned. Other sessions may still have local edits; Git transfers reviewed commits; dirty and untracked work stays machine-local. |

Keep SSH private keys, Bitwarden data, browser/mail profiles, provider logins,
chat databases, NetworkManager secrets and Syncthing identity local. Restore
those through existing backup/credential procedures. Do not sync whole app
state directories just to capture a few settings.

The linker adds the workstation/homelab SSH includes; the headless profile also
adds its GitHub-key fragment. Keys themselves are never copied into the repo.
For an SSH config managed by another symlink, add these directives to its source
at global scope instead:

```sshconfig
Include ~/Documents/config/ssh/workstations.conf
Include ~/Documents/config/ssh/homelab.conf
Host *
```

The GitHub key fragment is specific to `homelab-dev` and installed by its setup
script. The existing desktop was offline during this review; desktop runtime
and remote deployment have not been verified.
