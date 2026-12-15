#!/usr/bin/env bash
# rpl installer for a git clone. Idempotent: run it as often as you like.
#
#   Recommended location: ~/WS/bin/rpl   (change it with RPL_DIR=/other/path)
#
#   From a clone:   ~/WS/bin/rpl/install.sh
#   Without one:    gh repo clone ZeroCode0c/rpl ~/WS/bin/rpl && ~/WS/bin/rpl/install.sh
#
# What it does:
#   1. Clones the repo into $RPL_DIR if it isn't run from a clone.
#   2. Checks python3 (>= 3.8). No dependencies: no venv, no pip.
#   3. Links the agent skill into ~/.claude/skills/rpl.
#   4. Links the `rpl` command into ~/.local/bin.
set -euo pipefail

REPO="ZeroCode0c/rpl"
DEFAULT_DIR="$HOME/WS/bin/rpl"
SKILLS="${CLAUDE_SKILLS_DIR:-$HOME/.claude/skills}"
BIN="${RPL_BIN_DIR:-$HOME/.local/bin}"

say()  { printf '\033[36m▸\033[0m %s\n' "$*"; }
warn() { printf '\033[33m!\033[0m %s\n' "$*" >&2; }
die()  { printf '\033[31m✗\033[0m %s\n' "$*" >&2; exit 1; }

command -v python3 >/dev/null || die "python3 is missing"
python3 -c 'import sys; sys.exit(sys.version_info < (3, 8))' \
  || die "python3 >= 3.8 is needed (found $(python3 -V 2>&1))"

# 1. Where the repo is
self_dir="$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]:-$0}")")" 2>/dev/null && pwd || true)"
if [ -n "$self_dir" ] && [ -f "$self_dir/rpl.py" ]; then
  DIR="$self_dir"
else
  DIR="${RPL_DIR:-$DEFAULT_DIR}"
  if [ ! -f "$DIR/rpl.py" ]; then
    say "cloning $REPO into $DIR"
    mkdir -p "$(dirname "$DIR")"
    if command -v gh >/dev/null; then gh repo clone "$REPO" "$DIR"
    else git clone "https://github.com/$REPO.git" "$DIR"; fi
  fi
fi
say "repo: $DIR"
chmod +x "$DIR/bin/rpl" "$DIR/install.sh"

# 2. Agent skill (Claude Code)
mkdir -p "$SKILLS"
ln -sfn "$DIR/skills/rpl" "$SKILLS/rpl"
say "skill linked: $SKILLS/rpl"

# 3. The `rpl` command
mkdir -p "$BIN"
ln -sfn "$DIR/bin/rpl" "$BIN/rpl"
say "command linked: $BIN/rpl"
case ":$PATH:" in *":$BIN:"*) ;; *)
  warn "$BIN is not on your PATH; add it or use $DIR/bin/rpl" ;;
esac

"$BIN/rpl" --help >/dev/null || die "$BIN/rpl --help failed"

cat <<EOT

✓ rpl installed.

  Try it:            rpl name '*.txt' snake --dry-run
  From your AI:      "use rpl to rename these files" (the rpl skill does the rest)
EOT
