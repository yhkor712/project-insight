#!/usr/bin/env bash
set -euo pipefail

# Install the bundled resources only. No network, sudo, or shell configuration changes.
target=both
replace=0
while [ "$#" -gt 0 ]; do
  case "$1" in
    claude|codex|both) target="$1";;
    --replace) replace=1;;
    -h|--help) echo "Usage: bash install.sh [claude|codex|both] [--replace]"; exit 0;;
    *) echo "Unknown argument: $1" >&2; exit 2;;
  esac
  shift
done
src="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
command -v python3 >/dev/null || { echo "Python 3.9+ is required." >&2; exit 1; }
python3 -c 'import sys; sys.exit(sys.version_info < (3, 9))' || { echo "Python 3.9+ is required." >&2; exit 1; }
claude_root="${CLAUDE_CONFIG_DIR:-$HOME/.claude}/skills"
codex_root="$HOME/.agents/skills"
roots=()
case "$target" in
  claude) roots=("$claude_root");;
  codex) roots=("$codex_root");;
  both) roots=("$claude_root" "$codex_root");;
esac
# Check both destinations before making changes.
for root in "${roots[@]}"; do
  dest="$root/project-insight"
  if [ -e "$dest" ] || [ -L "$dest" ]; then
    if [ -L "$dest" ] || [ ! -f "$dest/SKILL.md" ] || ! grep -Eq '^name: project-insight[[:space:]]*$' "$dest/SKILL.md"; then
      echo "Refusing to replace unexpected destination: $dest" >&2; exit 1
    fi
    if [ "$replace" -ne 1 ]; then
      echo "Already installed: $dest. To update with backup, use --replace." >&2; exit 1
    fi
  fi
done
for root in "${roots[@]}"; do
  mkdir -p "$root"
  dest="$root/project-insight"
  stage="$(mktemp -d "$root/.project-insight-install.XXXXXX")"
  trap 'rm -rf -- "$stage"' EXIT
  cp -R "$src/SKILL.md" "$src/agents" "$src/assets" "$src/references" "$src/scripts" "$stage/"
  backup=""
  if [ -e "$dest" ]; then
    backup_root="$(dirname "$root")/skill-backups"
    mkdir -p "$backup_root"
    backup="$(mktemp -d "$backup_root/project-insight.XXXXXX")"
    mv "$dest" "$backup/project-insight"
    echo "Previous installation backed up: $backup/project-insight"
  fi
  if ! mv "$stage" "$dest"; then
    if [ -n "$backup" ] && [ ! -e "$dest" ]; then mv "$backup/project-insight" "$dest"; fi
    exit 1
  fi
  trap - EXIT
  echo "Installed: $dest"
done
echo "Claude Code: /project-insight | Codex: \$project-insight"
