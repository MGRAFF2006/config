# Hetzner development VM

This VM also manages homelab-services and, through a fixed command list,
homelab-pve: [access without the laptop](../HOMELAB.md#access-without-the-laptop).

## Agent administration — verified 2026-12-13

From the local `humunkulud` account, the existing `agent` account ran
a non-interactive sudo check as root without cached authorization.
Use the [local administrative workflow](../../workflows/environment.md#administrative-access).
Keep ordinary project files under their existing owner.

## T3 disconnect recovery and agent memory budget — verified 2026-11-13

The VM answered private pings but SSH and the guest agent timed out. It drove
roughly 500 MiB/s of SSD reads; T3 recorded heavy major page faults and a
41-second event-loop stall. Journald reported memory pressure before the stall.
The graceful reboot failed; a user-authorized reset restored SSH, the guest
agent and the linked T3 relay. Today's exact offending process was not captured.
Earlier logs also show global OOM kills, including the T3 server.

T3's automatic agent limit allowed about 27 GiB of a 32 GiB VM, without accounting
for the separate Windows container's 8 GiB limit, mail or the server. The managed
`app-t3code.slice` parent got a 14 GiB soft threshold and 16 GiB hard limit. Since
the VM grew to 64 GiB on 2026-12-30, they are 44 GiB and 48 GiB.
This contains agent workloads even when T3 rewrites its child slice's limits;
T3's connection service and mail run outside that parent. Under excess load,
agent jobs can be throttled or killed rather than consuming the entire VM.
Docker containers are outside this budget and still require their own limits.

Apply with `bash scripts/setup-homelab-t3-memory.sh` from this config checkout;
verify with `bash scripts/setup-homelab-t3-memory.sh --check`. Normal homelab
setup includes it. Applying the limit reloads the user manager without restarting
T3. Recovery: remove `~/.config/systemd/user/app-t3code.slice.d/50-homelab-memory.conf`
and run `systemctl --user daemon-reload`. The original full workload was not
replayed, so this is verified containment rather than proof of every disconnect's
cause.

## Windows browser desktop — provisioned 2026-11-04

Windows 11 Pro and Office LTSC Professional Plus 2024 run in Docker container
`windows-vm`, using nested KVM.
Full graphical console: <https://homelab-dev.tail03caec.ts.net/windows/>, private
through Tailscale; the existing T3 route at `/` is preserved. Windows account
`Mathis` has a generated password saved in Bitwarden as **Homelab Windows VM**.
The console opens the automatically signed-in Windows session.

Configuration and operating commands: [Windows VM](../../../headless/windows-vm/README.md).
The 96 GiB growable Windows disk lives in `/srv/development/windows-vm` on
the development data disk. Four CPU cores, 6 GiB guest RAM,
8 GiB container limit, no GPU or audio. Only the
console's loopback port 8006 is published; no public or direct RDP/VNC endpoint.
The first evaluation disk is preserved separately. Provisioning installs the
private QEMU Guest Agent, restores normal UAC/update/SMB settings, and checks
Windows and Office activation results; see the operating guide for details.

## Asahi kernel cross-builds — verified 2026-11-03

Native LLVM/Clang 19.1.7, distribution Rust 1.85.1 with matching source,
bindgen 0.71.1 and the remaining build dependencies are installed. Restore
or check with `scripts/setup-asahi-build.sh`; build using
`scripts/asahi-build.sh` and [the build guide](../../../docs/asahi-kernel-build.md).
The build wrapper selects `/usr/bin/rustc`; the existing rustup default
remained Rust 1.99.0 before and after verification.

`~/Projects/asahi-linux` points to `/srv/development/projects/asahi-linux`,
branch `experiment/asahi-7.2.15`, at commit
`58542935ba8be69599aaed5f785b551099a86ab2`. It shares Git objects with the
preserved partial clone at `~/Projects/linux`. `~/.cache/asahi-linux` points
to `/srv/development/build/asahi-linux`, keeping source and build outputs
on the development disk. The ARM64 16 KiB/Rust configuration and all eleven
changed C objects plus Asahi GPU/AOP/PMP/SEP Rust objects compiled successfully.
The complete `Image modules dtbs` build also passed, producing release
`7.2.15-g58542935ba8b`, AArch64 Apple modules and 110 valid Apple device-tree
blobs. A cached `kernel/fork.o` build preserved the object's timestamp and hash.
Hardware boot, module loading and runtime behavior remain unverified.
Rust 1.85.1 warns about the pre-existing `unnecessary_transmutes` lint attribute
in `drivers/gpu/drm/asahi/float.rs`; this file is unchanged by the update.

## Worktree storage and T3 recovery — 2026-11-03

The 172 GiB SSD root disk filled, and `t3code.service` failed. Removing the
rebuildable npm download cache allowed T3 to start; local HTTP and the laptop's
Tailscale HTTPS endpoint returned 200, and the managed Connect relay registered.

VM 110 now has an additional 512 GiB disk on the healthy `bulk` HDD mirror,
serial `homelab-dev-worktrees`, ext4 label `dev-worktrees`. It mounts at
`/srv/development`; the worktrees bind-mount at `~/.t3/worktrees` so existing
paths remain valid. The database, runtime and ordinary `~/Projects` checkouts
remain on SSD. HDD builds may be slower. The disk has `backup=1` and is covered
by the existing nightly VM backup job; today's pre-migration backup completed
at 02:53 Europe/Berlin.

Mount definitions, the T3 missing-mount guard and recovery instructions live in
[the storage setup](../../../systemd/homelab-dev/README.md). Reinstall on this
host with `bash scripts/install-homelab-dev-storage.sh` after mounting the disk
and preparing the verified worktree copy. This installer does not migrate or
delete data.

## Git-only config — verified 2026-10-25

The receive-only config Syncthing registration was removed after Mathis moved
software and the agent kit to Git-only. Files and independent dirty work remain
local. The existing default `~/Sync` registration is preserved. Repeat scope
setup with `scripts/configure-personal-sync.py`; see
[scope and recovery](../../../docs/personal-sync.md). Fetch and integrate
reviewed config commits explicitly; there is no live config-sync propagation.

- Verified 2026-10-02 via SSH, systemd, Tailscale, and installed CLI checks.
- Tailscale name / SSH alias: `homelab-dev`, IPv4 `100.108.73.48`.
- Debian 13 VM 110 on `homelab-pve`, login user `humunkulud`, no desktop.
- 10 vCPU backed by Xeon E5-1650 v3, 64 GiB RAM (both verified 2026-12-30), 172 GiB SSD root plus
  512 GiB HDD worktree storage; no GPU.
- Intended for remote development and unattended AI work. Host stays on;
  laptop sleep and SSH logout do not stop the background service.
- Config checkout: `~/Documents/config`, cloned from MGRAFF2006/config;
  the current shared agent kit and installer were copied from the laptop.
  Focused dry-run/install/check completed. No full desktop dotfile profile.
- Syncthing installed but not paired or running; synchronization is pending.
- T3 Code 0.0.44 and Codex CLI 0.160.0 installed by their standalone installers
  at `~/.local/bin`. Git, SSH, rsync, tmux, ripgrep, Docker, Compose v2,
  Node.js/npm, and build tools are installed.
- T3 `t3code.service` active and enabled, systemd user lingering enabled;
  service PATH includes `~/.local/bin` so it can locate Codex.
- Tailscale Serve maps HTTPS to loopback T3 server at port 3773:
  https://homelab-dev.tail03caec.ts.net. Operator permission belongs to
  `humunkulud`. Client pairing/login remains machine-local.
- In T3 Code, add an SSH environment `homelab-dev`, or generate a fresh
  pairing link with `~/.local/bin/t3 pair --tailscale` on this VM.
- Provider credentials were not copied. Normal browser OAuth with an SSH
  callback tunnel completed Codex sign-in; `codex login status` confirms
  Logged in using ChatGPT. Device-code login is disabled in this account.
- Verify: `ssh homelab-dev 'export PATH="$HOME/.local/bin:$PATH"; t3 --version;
  codex --version; systemctl --user is-active t3code.service;
  loginctl show-user humunkulud -p Linger'`.
- Read project-specific instructions and use remote tmux for builds. Do not
  assume the global laptop/desktop Arch package commands apply to Debian.
- Host, other guests, networking, and shared storage: [topology](../HOMELAB.md).
