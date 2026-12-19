#!/usr/bin/env bash
# Pre-push secret scan for a public repo.
# Rule (19 Dec 2026): every file pushed to a public repo is scanned first. If a secret
# ever lands in a commit it is treated as exposed and rotated, even if removed later.
#
# Two passes:
#   1) patterns   - the shapes secrets take (tokens, keys, passwords, URL userinfo)
#   2) the value  - the repo's own remote token searched across the tree AND all history,
#                   which catches a real credential that no pattern would flag.
set -uo pipefail
REPO="${1:-${PRAYER_REPO:-$PWD}}"
cd "$REPO"

fail=0

# 1) pattern pass over every tracked file
PAT="ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|gho_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{12,}|-----BEGIN [A-Z ]*PRIVATE KEY|xox[baprs]-[A-Za-z0-9-]{10,}|sk-[A-Za-z0-9]{20,}|AIza[0-9A-Za-z_-]{30,}|https://[A-Za-z0-9._-]+:[A-Za-z0-9._~%!$&()*+,;=-]+@[A-Za-z0-9.-]+"
hits=$(git grep -nIE "$PAT" -- . 2>/dev/null || true)
if [ -n "$hits" ]; then
  echo "SECRET SCAN: pattern hit"; echo "$hits" | head -10; fail=1
fi

# a keyword hit is only a warning: these words appear in ordinary prose and code
warn=$(git grep -nIiE '(password|passwd|api[_-]?key|secret|token)[[:space:]]*[:=][[:space:]]*[^[:space:]]{6,}' -- . 2>/dev/null || true)
if [ -n "$warn" ]; then
  echo "SECRET SCAN: keyword assignment worth a look (not blocking)"; echo "$warn" | head -10
fi

# 2) value pass: the token in the remote URL, if any
TOK=$(git config --get remote.origin.url 2>/dev/null | sed -n 's|^https://\([^@]*\)@.*|\1|p')
if [ -n "$TOK" ]; then
  if git grep -qF "$TOK" -- . 2>/dev/null; then
    echo "SECRET SCAN: the remote token appears in a tracked file"; fail=1
  fi
  if [ -n "$(git log --all --oneline -S"$TOK" -- . 2>/dev/null)" ]; then
    echo "SECRET SCAN: the remote token appears in the commit history"; fail=1
  fi
else
  echo "SECRET SCAN: no https token in the remote URL (ssh or none) - value pass skipped"
fi

if [ "$fail" = "1" ]; then
  echo "REFUSING PUSH: secret scan failed"; exit 1
fi
echo "secret scan ok: no credential pattern, remote token not in tree or history"
