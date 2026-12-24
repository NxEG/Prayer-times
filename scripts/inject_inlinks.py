#!/usr/bin/env python3
"""Re-inject every internal link the specs declare into the page it belongs on.

The builder writes a page from its spec from scratch, so a link injected into that page by
another unit disappears the next time the page is rebuilt. That happened on 24 Dec 2026 and
nobody saw it. This script makes the injection a build step instead of a manual repair: run
it for the page just written (unit.py does) or for every page (--all).

Idempotent: a page that already carries the link is left alone.
"""
import argparse
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from check_inlinks import manifest, ROOT


def inject(page_rel, rows):
    path = os.path.join(ROOT, page_rel)
    if not os.path.exists(path):
        return 0
    s = open(path, encoding="utf-8").read()
    added = 0
    for r in rows:
        if r["target"].lstrip("/") != page_rel.lstrip("/"):
            continue
        href = "/blog/%s.html" % r["from"]
        # Skip only when THIS injected paragraph is already there. A page can carry the
        # same href inside a related-articles card, and that is not the injected link: on
        # 24 Dec 2026 five of thirty-one rows looked injected because of exactly that.
        para = '<p><a href="%s"><strong>%s</strong></a></p>' % (href, r.get("label") or r["from"])
        if para in s:
            continue
        after = r.get("after")
        if not after:
            continue
        idx = s.find(after)
        if idx == -1:
            print("WARN %s: anchor %r not found, link %s not injected" % (page_rel, after, href))
            continue
        if not after.lstrip().startswith("<"):
            j = s.rfind("<", 0, idx)
            if j != -1:
                idx = j
        s = s[:idx] + para + '\n' + s[idx:]
        added += 1
    if added:
        open(path, "w", encoding="utf-8").write(s)
    return added


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--page", help="page to fix, relative to the repo root")
    ap.add_argument("--all", action="store_true")
    args = ap.parse_args()
    rows = manifest()
    targets = sorted({r["target"] for r in rows}) if args.all else [args.page]
    total = 0
    for t in targets:
        n = inject(t, rows)
        if n:
            print("%s: injected %d link(s)" % (t, n))
        total += n
    print("total injected: %d" % total)


if __name__ == "__main__":
    main()
