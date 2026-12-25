# ~/.zshrc — humunkulud's ZSH config loader
# Part of ~/Documents/config — DO NOT EDIT DIRECTLY
# Edit files in ~/.config/zshrc/ instead

# If not running interactively, bail out
[[ $- != *i* ]] && return

export XDG_CONFIG_HOME="${XDG_CONFIG_HOME:-$HOME/.config}"

# Load modular config (alphabetical order: 00, 10, 20, 30, 40, 50)
for _f in "$XDG_CONFIG_HOME"/zshrc/*.zsh; do
  [[ -f $_f ]] && source "$_f"
done
unset _f

# Load machine-specific overrides
# Priority: 1) MACHINE_TYPE env var, 2) $HOST (zsh built-in), 3) /etc/hostname fallback
# Hostnames are distinct since 2026-08: 'laptop' (KDE) and 'desktop' (DWM)
_machine_type="${MACHINE_TYPE:-${HOST:-$(cat /etc/hostname 2>/dev/null)}}"

_host_config="$XDG_CONFIG_HOME/zshrc.d/${_machine_type}.zsh"
[[ -f $_host_config ]] && source "$_host_config"
unset _host_config _machine_type

# Load any personal customizations (not tracked in git)
[[ -f ~/.zshrc_custom ]] && source ~/.zshrc_custom

# Vite+ writes this file when it is installed (https://viteplus.dev).
if [[ -r "$HOME/.config/vite-plus/env" ]]; then source "$HOME/.config/vite-plus/env"; fi
