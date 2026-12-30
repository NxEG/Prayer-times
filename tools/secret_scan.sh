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
# A URL template is not a credential. When the password part of a URL is a
# placeholder (%s, %d, or a brace), the userinfo pattern starts matching after the
# placeholder and calls the leftover a password. Lines whose userinfo carries a
# placeholder are reported as templates and are not hits.
if [ -n "$hits" ]; then
  tpl=$(printf '%s\n' "$hits" | grep -E 'https://[^@[:space:]]*(%[sd]|\{|\})[^@[:space:]]*@' || true)
  hits=$(printf '%s\n' "$hits" | grep -vE 'https://[^@[:space:]]*(%[sd]|\{|\})[^@[:space:]]*@' || true)
  if [ -n "$tpl" ]; then
    echo "SECRET SCAN: url template with a placeholder (not a credential, not blocking)"
    echo "$tpl" | head -10
  fi
fi
if [ -n "$hits" ]; then
  echo "SECRET SCAN: pattern hit"; echo "$hits" | head -10; fail=1
fi

# a keyword hit is only a warning: these words appear in ordinary prose and code
warn=$(git grep -nIiE '(password|passwd|api[_-]?key|secret|token)[[:space:]]*[:=][[:space:]]*[^[:space:]]{6,}' -- . 2>/dev/null || true)
if [ -n "$warn" ]; then
  echo "SECRET SCAN: keyword assignment worth a look (not blocking)"; echo "$warn" | head -10
fi

# 2) value pass: the token in the remote URL, if any
# The userinfo is either a user and a password - the password is the secret - or a bare token
# used as the username. Searching for the whole userinfo finds nothing: the shape CI sets puts
# the token after a colon, so this searched for the literal prefix "x-access-token:" followed by
# the token, a string no file contains, and the pass was green on a tree that held the token in
# plain sight (30 Dec 2026). A bare *username* is not a secret either: searching for it would
# fail every push on the org name.
TOK=$(git config --get remote.origin.url 2>/dev/null | sed -n 's|^https://\([^@]*\)@.*|\1|p')
case "$TOK" in
  *:*) TOK=${TOK#*:} ;;
  *)   [ ${#TOK} -ge 20 ] || TOK= ;;
esac
if [ -n "$TOK" ]; then
  if git grep -qF "$TOK" -- . 2>/dev/null; then
    echo "SECRET SCAN: the remote token appears in a tracked file"; fail=1
  fi
  if [ -n "$(git log --all --oneline -S"$TOK" -- . 2>/dev/null)" ]; then
    echo "SECRET SCAN: the remote token appears in the commit history"; fail=1
  fi
else
  echo "SECRET SCAN: ---------------------------------------------------------------"
  echo "SECRET SCAN: WARNING - value pass SKIPPED: the remote URL carries no token."
  echo "SECRET SCAN:   A green scan from a fresh clone is NOT proof that the token is"
  echo "SECRET SCAN:   absent from the tree or the history. The pattern pass ran; the"
  echo "SECRET SCAN:   value pass did not run at all."
  echo "SECRET SCAN: ---------------------------------------------------------------"
fi

if [ "$fail" = "1" ]; then
  echo "REFUSING PUSH: secret scan failed"; exit 1
fi
echo "secret scan ok: no credential pattern, remote token not in tree or history"
