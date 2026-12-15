#!/usr/bin/env bash
# Symlink shared instructions and skills; leave authentication and runtime state local.
set -euo pipefail

# The trailing "." keeps a newline at the end of the checkout path visible.
repo_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P && printf .)"
repo_root="${repo_root%$'\n.'}"
agent_home="${AGENT_KIT_HOME:-$HOME}"
codex_root="${CODEX_HOME:-$agent_home/.codex}"
config_root="${XDG_CONFIG_HOME:-$agent_home/.config}"
backup_base="$agent_home/.local/share/agent-kit-backups"
mode="${1:-install}"
case "$mode" in
  install|--dry-run|--check) ;;
  *) echo "Usage: $0 [--dry-run|--check]" >&2; exit 2 ;;
esac
[[ $# -le 1 ]] || { echo "Expected at most one argument" >&2; exit 2; }

# Refuse unusual roots before any change instead of handling them. Command
# substitutions such as dirname drop trailing newlines, so a guard could check
# a sibling path.
for root in "$repo_root" "$agent_home" "$codex_root" "$config_root"; do
  if [[ "$root" == *$'\n'* ]]; then
    echo "Refusing a path that contains a newline: ${root@Q}" >&2
    exit 1
  fi
done
# Backups must stay in one real directory for the whole run. Through a link,
# replacing a managed link later in the run could redirect them.
for path in "$agent_home/.local" "$agent_home/.local/share" "$backup_base"; do
  if [[ -L "$path" ]]; then
    echo "Refusing a symlinked backup directory: $path" >&2
    exit 1
  fi
done

backup_root=""
failures=0
guard_destination() {
  local parent
  parent="$(readlink -m -- "$(dirname -- "$1")")"
  if [[ "$parent" == "$repo_root" || "$parent" == "$repo_root/"* ]]; then
    echo "Refusing to change a destination inside the source repo: $1" >&2
    exit 1
  fi
}

backup_name_is_contained() {
  local rest="$1" path="$backup_root" part
  while [[ -n "$rest" ]]; do
    part="${rest%%/*}"
    [[ "$rest" == */* ]] && rest="${rest#*/}" || rest=""
    case "$part" in ""|.|..) return 1 ;; esac
    path="$path/$part"
    if [[ -n "$rest" ]]; then
      if [[ -L "$path" ]] || { [[ -e "$path" ]] && [[ ! -d "$path" ]]; }; then return 1; fi
    fi
  done
  [[ ! -e "$path" && ! -L "$path" ]]
}

backup_path() {
  local dst="$1" relative
  guard_destination "$dst"
  if [[ -z "$backup_root" ]]; then
    # A home inside the checkout must not receive local files as backups.
    guard_destination "$backup_base/new-backup"
    mkdir -p -- "$backup_base"
    backup_root="$(mktemp -d "$backup_base/$(date +%Y%m%d-%H%M%S)-XXXXXX")"
  fi
  relative="${dst#"$agent_home"/}"
  [[ "$relative" != "$dst" ]] || relative="external$dst"
  # Configured roots may be relative or contain `..` and symlinks, and earlier
  # backups in this run may be symlinks. Keep the readable path only when it
  # stays a fresh entry below real directories of this run's backup directory.
  if ! backup_name_is_contained "$relative"; then
    local extra=1
    while [[ -e "$backup_root/other-$extra" || -L "$backup_root/other-$extra" ]]; do
      extra=$((extra + 1))
    done
    relative="other-$extra/${dst##*/}"
    [[ "$relative" != "other-$extra/" && "$relative" != "other-$extra/." && "$relative" != "other-$extra/.." ]] || relative="other-$extra/entry"
  fi
  [[ "$relative" != */* ]] || mkdir -p -- "$backup_root/${relative%/*}"
  mv -- "$dst" "$backup_root/$relative"
  echo "BACKUP $dst -> $backup_root/$relative"
}

link_path() {
  local src="$1" dst="$2"
  [[ -e "$src" ]] || { echo "Missing source: $src" >&2; exit 1; }
  if [[ -L "$dst" && "$(readlink -- "$dst")" == "$src" ]]; then
    [[ "$mode" != "--check" ]] || echo "OK $dst"
    return
  fi
  case "$mode" in
    --check)
      echo "MISSING or different link: $dst"
      failures=$((failures + 1)) ;;
    --dry-run) echo "LINK $dst -> $src (back up existing destination)" ;;
    install)
      guard_destination "$dst"
      mkdir -p -- "$(dirname -- "$dst")"
      if [[ -e "$dst" || -L "$dst" ]]; then backup_path "$dst"; fi
      ln -s -- "$src" "$dst"
      echo "LINK $dst -> $src" ;;
  esac
}

# Older setups linked these whole roots. Localize them before touching children;
# otherwise a child path can be the shared source directory itself.
for skill_root in "$codex_root/skills" "$agent_home/.claude/skills"; do
  if [[ -L "$skill_root" && "$skill_root" -ef "$repo_root/agent/skills" ]]; then
    case "$mode" in
      install) backup_path "$skill_root"; mkdir -p -- "$skill_root" ;;
      --dry-run) echo "LOCALIZE skill root: $skill_root (back up existing link)" ;;
      --check) echo "SHARED skill-root link needs migration: $skill_root"; failures=$((failures + 1)) ;;
    esac
  fi
done

for target in "$agent_home/AGENTS.md" "$codex_root/AGENTS.md" \
  "$config_root/opencode/AGENTS.md" "$agent_home/.claude/CLAUDE.md" \
  "$agent_home/.claude/AGENTS.md"; do
  link_path "$repo_root/agent/AGENTS.md" "$target"
done

# Linking the whole directory makes future shared skills available after sync.
link_path "$repo_root/agent/skills" "$agent_home/.agents/skills"
for skill in "$repo_root"/agent/skills/*; do
  [[ -f "$skill/SKILL.md" ]] || continue
  name="$(basename -- "$skill")"
  # Claude also writes account-downloaded skills here; keep its root machine-local.
  link_path "$skill" "$agent_home/.claude/skills/$name"
  # Retire only duplicate kit links, or a byte-identical old Codex skill copy.
  for legacy in "$agent_home/.cursor/skills/$name" "$codex_root/skills/$name"; do
    # An ancestor may alias the shared tree; this is the source, not a copy.
    [[ ! -L "$legacy" && "$legacy" -ef "$skill" ]] && continue
    # CODEX_HOME may be ~/.claude; then this is the Claude link made above.
    [[ "${legacy%/*}" -ef "$agent_home/.claude/skills" ]] && continue
    if [[ -L "$legacy" && "$(readlink -- "$legacy")" == "$skill" ]] || \
      { [[ -d "$legacy" && ! -L "$legacy" ]] && diff -qr -- "$legacy" "$skill" >/dev/null; }; then
      case "$mode" in
        install) backup_path "$legacy" ;;
        --dry-run) echo "RETIRE duplicate skill: $legacy (back up)" ;;
        --check) echo "DUPLICATE skill: $legacy"; failures=$((failures + 1)) ;;
      esac
    fi
  done
done

# Removed skills no longer occur in the discovery loop. Match only links
# installed from this checkout, leaving local and provider-managed copies alone.
for name in clarify-work audit-agent-failures write-agents-md prune-agent-context \
  ponytail research-notes diagnose-bug verify-app release-readiness daily-brief \
  jch-content machines onboard-machine takeover modernize file-pr leaving-pr-comments \
  babysit-pr sol-loop council full-send full-stop; do
  retired="$repo_root/agent/skills/$name"
  [[ ! -e "$retired/SKILL.md" && ! -L "$retired" ]] || continue
  for skill_root in "$agent_home/.claude/skills" "$codex_root/skills" "$agent_home/.cursor/skills"; do
    legacy="$skill_root/$name"
    [[ -L "$legacy" && "$(readlink -- "$legacy")" == "$retired" ]] || continue
    case "$mode" in
      install) backup_path "$legacy" ;;
      --dry-run) echo "RETIRE skill: $legacy (back up)" ;;
      --check) echo "RETIRED skill link: $legacy"; failures=$((failures + 1)) ;;
    esac
  done
done

# Retire this kit's Cursor rules now that Cursor is no longer used.
for legacy in "$agent_home/.cursor/rules/agent-kit.mdc" \
  "$agent_home/.cursor/rules/letter.mdc" "$agent_home/.cursor/rules/personal-machines.mdc"; do
  if [[ -L "$legacy" && "$(readlink -f -- "$legacy")" == "$repo_root/agent/AGENTS.md" ]]; then
    case "$mode" in
      install) backup_path "$legacy" ;;
      --dry-run) echo "RETIRE duplicate rule: $legacy (back up)" ;;
      --check) echo "DUPLICATE rule: $legacy"; failures=$((failures + 1)) ;;
    esac
  fi
done

if [[ "$mode" == "--check" ]]; then
  for tool in git ssh rsync tmux tailscale syncthing; do
    if command -v "$tool" >/dev/null 2>&1; then echo "OK $tool: $(command -v "$tool")"
    else echo "MISSING $tool"; failures=$((failures + 1)); fi
  done
  # Harnesses are optional per machine; report them without failing.
  for tool in claude codex opencode; do
    if command -v "$tool" >/dev/null 2>&1; then echo "OK $tool: $(command -v "$tool")"
    else echo "ABSENT $tool (optional harness)"; fi
  done
  if command -v tailscale >/dev/null 2>&1; then tailscale status || failures=$((failures + 1)); fi
  if command -v systemctl >/dev/null 2>&1; then
    systemctl --user is-active syncthing.service || echo "CHECK: Syncthing user service is not active"
  fi
  exit "$((failures > 0))"
fi
[[ -z "$backup_root" ]] || echo "Previous files: $backup_root"
echo "Shared kit linked. Restart agent sessions to reload context."
