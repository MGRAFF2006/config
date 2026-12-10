# Laptop

## System upgrades — verified 2026-12-10

Upgrade with a plain `yay` or with `topgrade`; see [system upgrades](../../../docs/system-upgrade.md).
`topgrade-bin` 18.0.0 is installed; `~/.config/topgrade.toml` is a plain copy of
`home/.config/topgrade.toml` until the local checkout is updated and relinked.
`reflector.timer` is enabled with `system/reflector/reflector.conf`; the
July mirrorlist is kept as `/etc/pacman.d/mirrorlist.2026-12-04.bak`.
.NET 11 comes from the AUR (`dotnet-host-bin`, `dotnet-runtime-bin`,
`dotnet-sdk-bin`, `dotnet-targeting-pack-bin`) so `youtubedownloader` can
upgrade from 1.17.1 to 1.17.2, which needs .NET 11; the repository .NET 10
runtime stays for `pinta`. Switch back to the
repository packages once they ship .NET 11. `python-dlib-git` was rebuilt
against libjxl 0.13 for face unlock.
AUR sources were reviewed on 2026-12-10. The stale self-built DMS companions
were replaced by the upstream-maintained `dux-search-bin`, `dux-calendar-bin`
and `dux-greeter-bin`; `ausweisapp2` 2.4.0 by the official `ausweisapp`; the
orphaned AUR `gearlever` by the Flathub user install. `superslicer-bin`,
`satisfactory-mod-manager` (duplicate of its AppImage) and
`goodnotes-electron` were removed. Synergy 3.6.2 stays until 3.9.1 is
downloaded from the Symless account.

## Boot/storage protection — audited 2026-11-15

Mathis chose encrypted storage and authenticated boot before TPM-based KWallet
auto-unlock. Current root/home are unencrypted Btrfs, Secure Boot is disabled,
and no verified complete laptop backup or booted recovery media is available.
The homelab mirror has candidate backup capacity. See the
[verified inventory, migration proposal and recovery prerequisites](../LAPTOP-PROTECTION.md).
No disk, boot, firmware or wallet-enrollment changes have been made.

## Howdy login and lock — verified 2026-11-14

The laptop's greetd and dankshell PAM stacks now try Howdy first, then password.
DMS 2.1 explicitly selects `/etc/pam.d/dankshell` via `lockPamPath`; its
externally-managed default otherwise selects the distro `login` stack. The
guarded shell patch starts one face attempt when the secured screen wakes,
retains password fallback and retries after display-off/sleep when no secret was
typed. Sudo, camera configuration and enrolled faces are unchanged.

The installed PAM files pass libpam control-flow checks for face success,
password fallback, failed authentication and prerequisite guards. Fifteen
headless checks of the production lock controller pass, including wake retry
and its stalled-PAM watchdog. The staged controller is loaded in the current
session; physical lock/unlock with the final settings remains untested.
System-file backups: `/var/backups/howdy-login-lock-20261114-163020/`.
Face-only login leaves the encrypted KWallet locked and can prompt separately.
See [authentication setup](../../../docs/hyprland-dms.md#keyring--howdy).

Review on 2026-11-24 found that this Howdy-first order lets a stalled camera
block password login and that a manual lock with the display on could unlock
at once. The repository now keeps both stacks password-first and the lock patch
starts face authentication only after a wake or lock-screen input. Typing
abandons a running face attempt, and the lock stack no longer accepts a blank
Unix password (`nullok` removed). The installer now edits
`~/.config/dms/settings.json`, which DMS 2.1 reads, and refuses when DMS
requires a security key as a second factor.

Interim live state since 2026-11-24 17:54 Berlin time (approved by Mathis): `greetd` and
`dankshell` are password-only (the `pam_howdy` line removed), and the
hand-added leading `auth sufficient pam_unix.so … likeauth nullok` line is gone
from `system-auth`, which is back to the pambase order. Backups:
`/etc/pam.d/{system-auth,greetd,dankshell}.backup-20261124-175457`. `sudo`
still tries Howdy first (the managed file). Face unlock returns only when the
installer and the lock patch staging are deliberately reapplied.

## Power and sleep — verified 2026-11-13

DMS now dims the built-in panel to 20% after 2 minutes idle, turns displays off
at 3 minutes, locks at 5 minutes, and suspends at 15 minutes on battery or
30 minutes on AC. Manual lock turns displays off after 20 seconds; lock before
suspend is enabled. Profiles select Power Saver on battery and Balanced on AC.

Control Center's coffee-cup **Keep Awake** tile is the explicit exception for
background jobs, including with the lid closed. Normal lid close now suspends;
the existing Hyprland bindings still turn only `eDP-1` off/on with the lid.
The old permanent lid service is inactive and guarded against older setup
reruns; Bluetooth audio claiming remains active without its laptop lid blocker.
Other computers retain the helper's original default.

All 15 power settings match disk and live DMS, the plugin loads, and the native
Keep Awake inhibitor acquires/releases correctly. Production-QML checks cover
manual adjustments, inhibitors, reconnect and restart restoration. A private
Wayland idle/wake check passed with a fake backlight. Physical lid-close and
suspend/resume were not tested. See [setup and recovery](../../../docs/laptop-power.md).


## Ladybird upgrade repair — verified 2026-11-09

`ladybird 20261101-2.1` is installed from the local
[recipe and recovery guide](../../../packages/aur-builds/ladybird/README.md).
It replaces four deprecated Rust atomic calls with their supported replacements,
retaining the upstream source pins and warnings-as-errors policy. The complete
`makepkg --noextract --force` build, including compilation of the Rust test
workspace, succeeded using the existing prepared AUR tree.
All 37 UTF-16 string tests passed. The installed browser passed a headless page
check with a temporary profile, exercising JavaScript, CSSOM mutation, computed
style, node cloning and Unicode text. Pacman's installed-file and database
checks passed. A headless screenshot rendered the expected text and styling
despite a Fontconfig config-access warning. The native GUI and an empty-cache
build were not exercised.

The AUR has since moved to tagged releases (`1:2026.47.7-1`). The recipe now
targets `1:2026.47.7-1.1` with the Rust patch carried forward; that build has
not been run or installed yet (2026-11-24).

## PDFium AUR upgrade hold — verified 2026-11-09

Pacman includes `/etc/pacman.d/pypdfium2-hold.conf` in its options, holding only
`python-pypdfium2` at the working bundled 5.14.0-1 build. The AUR 5.15.1-1
system-library dependency stops yay resolution without this hold. With it,
yay reaches build selection; no upgrades were installed during verification.
Import, a small PDF-page render and pacman's database check pass. This remains
a workaround that defers updates to this package and its bundled PDFium.
See [installation and recovery](../../../docs/pypdfium2-hold.md).

## Wispr overlay repair — verified 2026-11-05

Local `wispr-flow-appimage` release 7 restores the normal popup canvas and
uses renderer-reported X11 input regions without changing the painted shape.
Mathis confirmed complete popup visibility, clickable controls and stopped
flickering, but clicks through unused space still failed against native Wayland
applications. Hyprland 0.57.0 selected the whole XWayland rectangle regardless of
its input shape.

The bundled compositor plugin now honors the committed input region when
selecting Wispr indicator/menu windows. It leaves the Hub, configured focus
rules and window geometry alone. In isolated Hyprland, the actual Electron app
reproduced the failure before the plugin; afterward a virtual-pointer click
reached a native GTK/Wayland underlay, and Wispr's control still received clicks.
The packaged plugin also passed overlapping-overlay, empty-region and 30-update
geometry checks. It is loaded in the live session with no config errors, and
package verification found no altered files. User confirmation of this final
click-through change is pending. Rebuild the local package after compositor or
core-library upgrades; mismatched ABIs are refused.
Recipe release 8 (not installed yet) also keeps Chromium's sandbox enabled
instead of launching with `--no-sandbox`, and resends an input region lost to a
helper exit.
See the [repair and verification details](../../../packages/aur-builds/wispr-flow-appimage/README.md).

The native **Show Flow Bar at all times** preference is off at Mathis's request:
the resting bar is hidden, with active-use visibility managed by Wispr. The
preference is stored only in the app profile.

## Wispr Flow installation — verified 2026-11-05

The unofficial native Linux port is installed as
`wispr-flow-appimage 1.0.5+wispr1.6.1337-7`. The upstream AppImage checksum
passed. The local package repairs root-only directories and sets the bundled
Chromium sandbox to root-owned mode 04755. Pacman's file verification reports
no altered files. See the [recipe and restore instructions](../../../packages/aur-builds/wispr-flow-appimage/README.md).

The application rendered its sign-in screen in the isolated agent desktop.
`wispr-flow --doctor` passes its required checks on the real Hyprland session,
including uinput, all input devices and clipboard tools. Its missing-desktop-entry
warning checks the wrong filename; the application menu entry is installed.
Accessibility is initially disabled and the helper enables it at runtime.
Dictation was not exercised by this installation check.

## Login-screen appearance — verified 2026-11-05

The DMS greeter now uses live per-account settings, wallpaper/session data and
colors. Its existing user service retains Gio file events while native
profile-only sync repairs read access; twelve rapid mode-0600 atomic session
replacements were repaired successfully. The greeter account can read the
root-owned guarded renderer and live theme inputs. The renderer adds support
for the desktop's fixed corner radius and popup transparency; unknown package
builds fall back to the packaged UI.

The actual patched greeter rendered in a private nested Hyprland session, and
theme readback matched the desktop palette, text scale, corners and opacity.
PAM fingerprints and the running greetd process stayed unchanged. A fresh
login/logout remains untested. Apply/recover through the
[greeter theme guide](../../../docs/dms-greeter-theme.md).

## Wi-Fi stalls — investigated 2026-11-04, verified 2026-11-05

The RTL8922AE (`rtw89_8922ae`, kernel 7.2.14, Wi-Fi firmware 0.35.80.3)
showed multi-second local-gateway delays on both eduroam and an iPhone's
2.4 GHz hotspot. With MOMENTUM 4 disconnected, a 100-probe hotspot check
returned every reply without the multi-second stalls; the headset was then
reconnected. This implicates Bluetooth/Wi-Fi coexistence, but does not establish
the exact driver or firmware defect. Debugfs also reported Bluetooth coexistence
version 8 while the Wi-Fi driver expected 9. The installed Bluetooth firmware
was byte-identical to official upstream on 2026-11-04; do not replace it blindly.

`wireless-regdb` and `iw` were missing. The kernel reported that it could not
load `regulatory.db`. Both packages are now installed and listed in the laptop
hardware packages. After the next boot the regulatory database loaded, the
reported domain was DE, and 5 GHz association worked. This repairs a confirmed
missing prerequisite; it does not prove that the database caused all stalls.
The normal package setup includes these requirements.

NetworkManager now has **eduroam (5 GHz)**, cloned from **eduroam**, with
`802-11-wireless.band=a` and autoconnect priority 110. The original unrestricted
profile remains enabled at priority 100 as a fallback where only 2.4 GHz is
available. The active 5 GHz profile prevents roaming to 2.4 GHz within that
connection. Credentials remain solely in NetworkManager's machine-local store.
To recreate this preference once, after the original profile exists:

```bash
nmcli connection clone eduroam 'eduroam (5 GHz)'
nmcli connection modify 'eduroam (5 GHz)' 802-11-wireless.band a connection.autoconnect-priority 110
nmcli connection up 'eduroam (5 GHz)'
```

Rollback: activate `eduroam`, then delete `eduroam (5 GHz)` with `nmcli connection
delete`. Neither step deletes the original credentials. The iPhone profile was
not changed. No driver power-saving overrides were retained: disabling interface
power saving, reloading the driver and testing PCIe ASPM options did not reliably
eliminate the problem. The next boot restored default parameters, confirmed live.

On the active 5 GHz profile, 50 probes each to the gateway, public IPv4 and public
IPv6 destinations all returned. Google, GitHub and Cloudflare HTTPS requests
completed successfully. Tailscale reached homelab-dev through DERP; direct UDP
connectivity was unavailable during that check. These are short smoke checks;
active headset playback, long sessions and automatic fallback remain unverified.
See the [same-adapter report](https://github.com/lwfinger/rtw89/issues/408) for
related symptoms; its suggested workarounds are not proof of a local fix.

## Quick-access detail pages — verified 2026-11-04

The guarded DMS 2.0 UI override replaces the control-center tile grid with
full-panel detail pages instead of centering a second card over a dimmed panel.
Details fit their content within the display bounds; Back returns to the grid.
All built-in detail sections, keyboard Back/Escape and a smaller display were
exercised in a private nested Hyprland session. Audio used its unavailable-device
state there because that runtime has no PipeWire. Slider smoothing was active
alongside it at the time.

Retired 2026-11-24: the laptop runs DMS 2.1.2, which these 2.0.0 patches never
supported, and DMS 2.0.0 is no longer a supported fallback. The detail-page and
slider patches were removed from the repository.

## Desktop startup dependency — verified 2026-11-04

Private SSH now starts through `sshd-tailscale.timer`, retaining its existing
Tailscale-online ordering and loopback/Tailscale listeners. Its direct
`multi-user.target` enablement was removed with
`scripts/install-ssh-startup.sh`; neither SSH nor the desktop was restarted.
Previously, the Tailscale wait held `multi-user.target` for 65 seconds and
prevented DMS's power-profile service from starting during shell loading.
The Quickshell log recorded a 26-second configuration load.

The live dependency graph no longer puts SSH below `multi-user.target`;
a controlled systemd check confirmed the timer lets the desktop target proceed
while the SSH readiness wait runs. Fresh agent SSH and unchanged listener/PID
checks passed. Power settings were not changed. A fresh boot/login has not been
measured. See [the migration and rollback](../../../docs/hyprland-dms.md#slow-desktop-after-login-while-offline).


## Desktop refinements — verified 2026-11-04

Windows use 2 px corners; DMS controls use a fixed 4 px radius. The saved
appearance preset retains both choices. Workspace changes now use `slidefade 3%`
with the existing short duration and easing. An isolated nested Hyprland check
reproduced the abrupt disappearance with `slide 3%` and confirmed blended frames
in both populated-to-empty and empty-to-populated transitions with the fade.
The actual updated fragment loaded without config errors and reported 2 px
rounding in that compositor. DMS setting readback confirmed the shell radius.

## Readable wallpaper theming — verified 2026-11-03

Hyprland 0.57 / DMS 2.0 uses 2 px gaps with larger shell controls and 115%
text, small window corners, acrylic blur and fast subtle transitions. DMS's built-in
Material `garden` wallpaper is active with a cool accent selected in DMS; the previous
keyboard-reference wallpaper remains in `keyboards/corne/wallpaper.png`.

Apply the saved appearance with `scripts/configure-desktop-appearance.py --apply`
and toolkit integration with `scripts/configure-desktop-app-themes.py --apply`.
Both print local backups before changing settings. Initial task snapshots are
under `~/.local/state/config/desktop-refresh-2026-11-03/`. See
[appearance](../../../docs/desktop-appearance.md) and
[application theming](../../../docs/desktop-app-themes.md) for scope and recovery.

GTK3/4 use DMS's generated palette and adw-gtk3; Qt5/6 use the KDE platform
plugin (`plasma5-integration` / `plasma-integration`). Existing GTK font choices
are preserved. Alacritty, Zen, Neovim surfaces and VS Code share palette exports. Folder/place icons use generated local Papirus
overlays; application icons remain inherited.
Native Qt5/Qt6 and GTK3 palette queries matched generated background/text/accent;
Neovim's actual Normal highlight matched too. An automatic image change and
return to the Material wallpaper regenerated the palette/hook. Existing apps
may require reopening; self-rendered interfaces and web content remain app-specific.
Only the isolated compositor was captured for visual checks.

The per-monitor tag dispatcher also now recognizes `0` as disabled for
`binds.workspace_back_and_forth`. The original code toggled to the previous
tag because Lua treats zero as true. The isolated compositor reproduced
`2, 3, 3` ending on 2 before the fix and 3 afterward; local tag mapping is retained.


## Asahi kernel cross-builds — verified 2026-11-03

Native LLVM/Clang 23.1.4, Rust 1.99.1 with matching source, bindgen 0.73.2
and bc are available. Restore/check with `scripts/setup-asahi-build.sh`;
cross-build with `scripts/asahi-build.sh` as documented in
[the build guide](../../../docs/asahi-kernel-build.md). Build output is
`~/.cache/asahi-linux/build`; it is separate from the source checkout.

The Linux 7.2.15 experiment at `58542935ba8be69599aaed5f785b551099a86ab2`
configured with ARM64 16 KiB pages and the Asahi Rust GPU driver enabled.
All eleven changed C objects and `drivers/gpu/drm/asahi/asahi.o` compiled
successfully. No kernel was installed and no Apple hardware boot/runtime
test was performed. Prefer homelab-dev for full unattended builds.

## Personal-file sync — verified 2026-10-25

Syncthing now carries personal Documents, Downloads, Pictures, Music, Videos
and Calibre Library. Projects and this config/agent-kit checkout use Git;
their sync registrations were removed with local files preserved. Known
software roots inside Documents and generated caches are excluded. Apply or
preview through `scripts/configure-personal-sync.py`; see
[scope and recovery](../../../docs/personal-sync.md). The desktop was offline
during migration and needs the same setup when reachable. Uncommitted config
edits no longer propagate automatically between machines.

Portable interactive workstation. User: `humunkulud`; OS: Arch Linux;
Tailscale identity: `laptop` (`100.66.24.27`). Use the established Tailscale name
for connections. The local hostname alone does not identify this device.

## Capabilities

Ryzen AI 7 350, Radeon 860M integrated GPU, about 30 GiB usable RAM. Prefer it for
interactive coding, research, review, and light checks. Battery, heat, travel,
and suspension matter more than its memory capacity. Its XDNA2 NPU runs local
models through FastFlowLM; see [the setup and operation guide](../../../docs/laptop-npu.md).

Verified on 2026-10-02: current session is Hyprland on Wayland. KDE Plasma is
also part of the documented setup; do not assume which session is running.

## AI tools and supporting services

Verified on 2026-10-02:

| Component | Observation |
| --- | --- |
| Codex on PATH | `~/.npm-global/bin/codex`, CLI version `0.160.0` |
| Arch Codex package | `openai-codex 0.155.1-1`; differs from the PATH executable |
| OpenCode on PATH | `~/.opencode/bin/opencode`, version `1.18.25` |
| Arch OpenCode package | `opencode 2.0.12-1`; differs from the PATH executable |
| T3 Code | `t3code-bin 0.0.38-1`, launched through `~/.local/bin/t3code` |
| Thunderbird MCP | Add-on 0.9.2 enabled; authenticated API verified on `127.0.0.1:8765` (40 tools). Source: `~/Projects/thunderbird-mcp`; Codex registration: `scripts/configure-thunderbird-mcp.sh`. Connection tokens stay machine-local. |
| Cursor | Desktop app and CLI uninstalled on 2026-10-02; removed from the package list and agent-kit installation targets |
| Supporting tools | Git, gh, SSH, rsync, tmux, Node, Bun, Python, shellcheck available |
| Tailscale | `tailscaled` active |
| Syncthing | User service active; `Documents/config` is a configured share |
| Agent kit | Installed; readiness check passed; OpenCode discovered the six initial shared skills; the shared kit now also includes ponytail |
| Codex authentication | CLI login status detected an authenticated session; no credentials copied |

If behavior differs from package documentation, check `command -v codex`,
`command -v opencode`, and their `--version` output first. Do not delete or
replace either installation without a concrete reason.

## Connections and paths

- Config and Fleet: `~/Documents/config/agent/`.
- Personal work: `~/Documents/`; software under `~/Projects/` uses independent Git checkouts.
- Desktop: `ssh desktop`; SSH configuration resolves to `100.65.78.19`, user
  `humunkulud`, port 22. Reachability was not available during setup.
- T3 launcher and campus proxy source: `home/.local/bin/t3code` and
  `home/.config/t3code-proxy/` in the config repo. The campus relay workaround
  depends on desktop reachability. Diagnose that dependency if it fails.
- Leave provider logins, SSH private keys, T3 connection catalogs, and agent
  session databases machine-local.

## Lid close and recovery

Configured on 2026-10-02 at Mathis's explicit request: `laptop-lid-awake.service`
blocks logind's lid-close suspend during the graphical session. Hyprland turns
the built-in `eDP-1` display off on lid close and on when opened. Manual sleep
remains available; suspend before putting the awake laptop in a bag.

A local tmux session does not prevent manual suspension, and a graphical agent
thread may lose its connection after sleep. When back, reopen/reconnect the app,
inspect `git status`, check any running processes, and tell the agent to resume
from the existing work.

If a task must continue while this laptop sleeps, use the desktop when it is
online and keep the job in tmux **on the desktop**.
