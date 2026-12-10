#!/bin/sh
# Turns the secret check on for every git repo on this computer, now and later.
# Undo: git config --global --unset core.hooksPath && rm -rf ~/.config/git-secret-guard
set -e
src=$(cd "$(dirname "$0")" && pwd)
to="$HOME/.config/git-secret-guard"
old=$(git config --global core.hooksPath || true)
if [ -n "$old" ] && [ "$old" != "$to/hooks" ]; then
  echo "You already use a global hooks folder ($old). Nothing was changed."
  exit 1
fi
command -v python3 >/dev/null || { echo "python3 is needed. Nothing was changed."; exit 1; }
mkdir -p "$to/hooks"
cp "$src/check_secrets.py" "$to/check_secrets.py"
for h in applypatch-msg pre-applypatch post-applypatch pre-commit pre-merge-commit prepare-commit-msg commit-msg post-commit pre-rebase post-checkout post-merge pre-push pre-auto-gc post-rewrite; do
  cp "$src/hook" "$to/hooks/$h"
  chmod +x "$to/hooks/$h"
done
git config --global core.hooksPath "$to/hooks"
echo "Done. Every commit and push on this computer is now checked for keys."
