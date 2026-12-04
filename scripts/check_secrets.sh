#!/bin/sh
# Refuse to commit secrets. Usage:  scripts/check_secrets.sh          (scans staged files)
#                                   scripts/check_secrets.sh --all    (scans every tracked file)
# Install as a hook:  ln -sf ../../scripts/check_secrets.sh .git/hooks/pre-commit
set -u
cd "$(git rev-parse --show-toplevel 2>/dev/null || dirname "$0"/..)" || exit 2
if [ "${1:-}" = "--all" ]; then FILES=$(git ls-files); else FILES=$(git diff --cached --name-only --diff-filter=ACM); fi
[ -z "$FILES" ] && exit 0
BAD=0
# 1) forbidden file names
for f in $FILES; do
  case "$f" in
    .env.example) ;;
    .env|.env.*|*.pem|*.key|*.p12|*.pfx|*.db|*.db-*|*.sqlite|*.sqlite3|*.enc|data/users/*|id_rsa*|id_ed25519*)
      echo "BLOCKED file: $f"; BAD=1 ;;
  esac
done
# 2) secret-looking content
PATTERN='AKIA[0-9A-Z]{16}|ghp_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|sk-[A-Za-z0-9]{20,}|AIza[0-9A-Za-z_-]{30,}|xox[baprs]-[A-Za-z0-9-]{10,}|-----BEGIN [A-Z ]*PRIVATE KEY-----|(password|passwd|secret|api[_-]?key|token)[A-Za-z_]*[[:space:]]*[:=][[:space:]]*["'"'"'][A-Za-z0-9_/+=-]{12,}["'"'"']'
for f in $FILES; do
  [ -f "$f" ] || continue
  case "$f" in tests/*|scripts/check_secrets.sh|.env.example) continue ;; esac
  if grep -InE "$PATTERN" "$f" >/dev/null 2>&1; then
    echo "POSSIBLE SECRET in $f:"; grep -InE "$PATTERN" "$f" | cut -c1-120 | sed 's/^/   /'; BAD=1
  fi
done
if [ "$BAD" -ne 0 ]; then
  echo; echo "Commit blocked. Remove the secret, rotate it if it was ever pushed, and add the path to .gitignore."; exit 1
fi
echo "No secrets found."
