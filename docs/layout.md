# Repository layout

```
config/
├── packages/
│   ├── common.txt          # pacman packages on both machines
│   ├── laptop-kde.txt      # KDE Plasma + laptop-specific
│   ├── desktop-dwm.txt     # DWM + desktop-specific
│   ├── hyprland-dms.txt    # Optional Hyprland + DMS (additive)
│   ├── aur-common.txt      # AUR packages on both
│   ├── aur-desktop.txt     # Desktop-only AUR
│   ├── aur-laptop.txt      # Laptop-only AUR
│   ├── study.txt           # Optional academic tools (aur-study.txt from the AUR)
│   └── remove-desktop.txt  # Packages removed during PC cleanup
├── home/
│   ├── .zshrc              # ZSH loader (sources ~/.config/zshrc/*.zsh)
│   ├── .gitconfig          # Git config
│   ├── .xinitrc            # DWM startup (desktop only)
│   ├── .Xresources         # X11 resources (desktop only)
│   └── .config/
│       ├── hypr/           # Hyprland + DMS (optional session)
│       ├── zshrc/          # ZSH modules (00-init, 10-options, 20-aliases, ...)
│       ├── zshrc.d/        # Per-hostname ZSH overrides
│       ├── alacritty/      # alacritty.toml (base) + laptop.toml / desktop.toml
│       ├── fastfetch/      # Fastfetch config
│       ├── starship.toml   # Starship prompt (Nord theme)
│       └── nvim/           # Neovim config (kickstart.nvim) — versioned with Git
├── agent/                  # Personal AI kit and machine context
│   ├── README.md
│   ├── AGENTS.template.md  # Minimal project AGENTS.md starter
│   ├── philosophy.md
│   └── skills/             # Linked into ~/.agents/skills/ by install-agent-kit.sh
├── scripts/
│   ├── install.sh          # Packages/services on an existing Arch installation
│   ├── install-hyprland-dms.sh  # Additive Hyprland+DMS trial
│   ├── remove-hyprland-dms.sh   # Undo Hyprland+DMS packages
│   ├── link-home.sh        # Symlink config files from repo into $HOME
│   └── audit-system.sh     # Generate package/service reports
└── docs/
    ├── hyprland-dms.md     # Hyprland + DMS trial / rollback
    └── system-manifest.md  # Historical system inventory
```

## ZSH Config Modules

| File | Purpose |
|---|---|
| `00-init.zsh` | XDG dirs, PATH, EDITOR, colors |
| `10-options.zsh` | Shell options, history, completions |
| `20-aliases.zsh` | All aliases (modern CLI, navigation, git, docker, etc.) |
| `30-functions.zsh` | Shell functions (extract, svim, gcom, lazyg, etc.) |
| `40-prompt.zsh` | Starship init |
| `50-tools.zsh` | zoxide, fzf, fastfetch, GitHub CLI completions |

Machine-specific overrides go in `~/.config/zshrc.d/<hostname>.zsh`.
