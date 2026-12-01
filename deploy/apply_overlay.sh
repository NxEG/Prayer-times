#!/usr/bin/env bash
# Overlay deploy for prayertimessaudi.com / seocraft.net rebuilds.
# Copies the built tree INTO the repo clone. It NEVER deletes: every legacy
# asset already in the repo stays in place (offerimg/, images/, cl/, results/,
# img/, icons, old CSS/JS still referenced by the untouched o-* pages).
# Usage:  ./apply_overlay.sh /path/to/repo-clone /path/to/built-tree <manifest.txt>
set -euo pipefail
REPO="$1"; TREE="$2"; MANIFEST="$3"
[ -d "$REPO/.git" ] || { echo "error: $REPO is not a repo clone"; exit 1; }
cp -a "$TREE"/. "$REPO"/   # overwrite in place, delete nothing
missing=0; changed=0
while IFS=$'\t' read -r rel sha; do
  if [ ! -f "$REPO/$rel" ]; then echo "MISSING: $rel"; missing=$((missing+1));
  elif ! echo "$sha  $REPO/$rel" | sha256sum -c --quiet - 2>/dev/null; then changed=$((changed+1)); fi
done < "$MANIFEST"
echo "legacy assets: $(wc -l < "$MANIFEST") listed, $missing missing, $changed with different content (expected: 0 missing)"
[ "$missing" -eq 0 ] || exit 1
# broken-reference check: every relative src/href asset in the HTML must exist
refs=$(grep -hoE '(src|href)="(/[^"]+\.(png|jpe?g|webp|gif|ico|css|js|woff2?|svg|xml))"' "$REPO" --include='*.html' -r | sed -E 's/^(src|href)="([^"]+)"/\2/' | sort -u)
bad=0
for r in $refs; do
  case "$r" in /blog/*|/region-*|/prayer-times-*|/sitemap*|/cities*|/articles*) continue;; esac
  [ -f "$REPO$r" ] || { echo "BROKEN REF: $r"; bad=$((bad+1)); }
done
echo "referenced assets broken: $bad"
[ "$bad" -eq 0 ]
