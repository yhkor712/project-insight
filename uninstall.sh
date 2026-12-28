#!/usr/bin/env bash
set -euo pipefail
target="${1:-both}"
case "$target" in
  claude) roots=("${CLAUDE_CONFIG_DIR:-$HOME/.claude}/skills");;
  codex) roots=("$HOME/.agents/skills");;
  both) roots=("${CLAUDE_CONFIG_DIR:-$HOME/.claude}/skills" "$HOME/.agents/skills");;
  -h|--help) echo "Usage: bash uninstall.sh [claude|codex|both]"; exit 0;;
  *) echo "Usage: bash uninstall.sh [claude|codex|both]" >&2; exit 2;;
esac
for root in "${roots[@]}"; do
  dest="$root/project-insight"
  if [ ! -e "$dest" ] && [ ! -L "$dest" ]; then echo "Not installed: $dest"; continue; fi
  if [ -L "$dest" ] || [ ! -f "$dest/SKILL.md" ] || ! grep -Eq '^name: project-insight[[:space:]]*$' "$dest/SKILL.md"; then
    echo "Refusing to remove unexpected destination: $dest" >&2; exit 1
  fi
  backup_root="$(dirname "$root")/skill-backups"
  mkdir -p "$backup_root"
  backup="$(mktemp -d "$backup_root/project-insight.XXXXXX")"
  mv "$dest" "$backup/project-insight"
  echo "Uninstalled (backup retained): $backup/project-insight"
done
echo "No project reports or source files were changed."
