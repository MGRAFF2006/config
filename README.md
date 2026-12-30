# Arch Linux, in one place

My setup for a laptop and a desktop: dotfiles, package lists, and scripts that put everything back where it belongs. It is made for my two machines, but the parts are easy to read and borrow.

**Zsh + Starship · Neovim · Alacritty · Hyprland with Dank Material Shell · DWM**

![Hyprland desktop with a translucent bar and three tiled terminals: Neovim with the shell aliases, system information, and the files of this repository](docs/images/desktop.png)

*The laptop setup from this repository, started in a clean Arch container.*

## Look around

| Looking for | Where |
| --- | --- |
| Shell: options, aliases, functions, prompt | [`home/.config/zshrc/`](home/.config/zshrc), [`starship.toml`](home/.config/starship.toml) |
| Neovim, based on kickstart.nvim | [`home/.config/nvim/`](home/.config/nvim) |
| Hyprland | [`home/.config/hypr/`](home/.config/hypr), [guide](docs/hyprland-dms.md) |
| Package lists, for both machines and each one | [`packages/`](packages) |
| Instructions and skills for coding agents | [`agent/`](agent/README.md) |
| Everything else | [Repository layout](docs/layout.md) |

## Use it

**Look before you change anything.** Both profiles link my Git identity (`home/.gitconfig`) and add my SSH hosts. Change those files first if you are not me. Both scripts show what they would do with `--dry-run`.

On a machine that already has the programs, link the configuration into your home directory. This needs Git, Bash and Python 3. Run the last line only if the preview went through:

```bash
git clone https://github.com/MGRAFF2006/config ~/Documents/config
cd ~/Documents/config
bash scripts/link-home.sh laptop --dry-run
bash scripts/link-home.sh laptop
```

Files it replaces go to `~/.local/share/config-link-backups/`. It downloads nothing and starts no services. Use `desktop` for the DWM machine.

On a fresh Arch installation with network, a normal user, sudo and the `[multilib]` repository enabled. The first line already upgrades the system:

```bash
sudo pacman -Syu --needed git python
git clone https://github.com/MGRAFF2006/config ~/Documents/config
cd ~/Documents/config
bash scripts/install.sh laptop --dry-run
bash scripts/install.sh laptop
```

This upgrades the system, installs the official and AUR packages, links the configuration and enables services. It can take a long time. [Setup and maintenance](docs/setup.md) covers the options, how to undo a link, the steps that stay manual, and Syncthing.

## Status

I use it on the laptop. The desktop profile was not tested recently, and its window manager needs files that are not in here. Disk layout, boot, encryption, and secrets are left out on purpose. [What is covered and what is missing](docs/coverage.md) is the full list.

## Check changes

```bash
python3 scripts/check-config.py
bash scripts/audit-system.sh laptop
```

The first command checks scripts and settings and links everything into temporary home directories. It needs shellcheck, Git, SSH, rsync and tmux, and also runs on GitHub. The second one compares the machine with the package lists.

## License

My own work is under the [MIT licence](LICENSE). This does not include the parts that belong to others, for example themes, the Neovim base and several agent skills. They keep their own terms: see [third-party parts](THIRD_PARTY_NOTICES.md).
