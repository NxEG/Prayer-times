#!/usr/bin/env python3
"""Every internal link a unit injects into another page must be on that page.

Why this exists: on 24 Dec 2026 rebuilding `adhkar-taam-sharab` silently deleted the
"دعاء الزواج PDF" link that the `dua-zawaj` build had injected into it. The builder writes
a page from its spec from scratch, so anything injected into that page by another unit
disappears without a warning: no guard failed, the page still rendered, and the only
symptom was a missing internal link nobody was watching.

What it reads: the specs themselves. Each spec carries `inlink` (the page it links to),
`inlink_label` (the anchor text) and `inlink_after` (the heading it goes before). The
manifest is built from those fields, so it cannot drift from the specs.

Usage:
  python3 scripts/check_inlinks.py            # check every injected link in the repo
  python3 scripts/check_inlinks.py --live     # check the published pages instead
"""
import argparse
import ast
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def manifest():
    rows = []
    active = sorted(glob.glob(os.path.join(ROOT, "tools", "specs", "u*.py")))
    # Archived specs still declare links they injected into live pages, so they stay
    # tracked; but when an active spec declares the same injection, the archived row is a
    # duplicate of it and is dropped (one row per real injection).
    archived = sorted(glob.glob(os.path.join(ROOT, "tools", "specs", "_archive", "u*.py")))
    seen = set()
    for f in active + archived:
        try:
            tree = ast.parse(open(f, encoding="utf-8").read())
        except SyntaxError as e:
            print("cannot parse %s: %s" % (os.path.basename(f), e))
            continue
        spec = None
        for node in tree.body:
            if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", None) == "S":
                try:
                    spec = ast.literal_eval(node.value)
                except ValueError:
                    spec = None
        if not spec or "inlink" not in spec:
            continue
        key = (spec["inlink"], spec.get("slug"))
        if key in seen:
            continue
        seen.add(key)
        rows.append({
            "spec": os.path.basename(f),
            "from": spec.get("slug"),
            "target": spec["inlink"],
            "label": spec.get("inlink_label"),
            "after": spec.get("inlink_after"),
        })
    return rows


def page_text(target, live):
    if live:
        import urllib.request
        url = "https://prayertimessaudi.com/" + target.lstrip("/")
        return urllib.request.urlopen(url, timeout=30).read().decode("utf-8")
    path = os.path.join(ROOT, target)
    if not os.path.exists(path):
        return None
    return open(path, encoding="utf-8").read()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true")
    args = ap.parse_args()
    rows = manifest()
    missing = []
    for r in rows:
        text = page_text(r["target"], args.live)
        if text is None:
            missing.append((r, "page does not exist"))
            continue
        href = "/blog/%s.html" % r["from"]
        if ('href="%s"' % href) not in text:
            missing.append((r, "link missing (%s)" % href))
            continue
        # Placement. Two legitimate shapes exist: the injected paragraph that sits
        # immediately before the named heading (what unit.py writes today), and an inline
        # link in the body prose (how the older units were written). The first must be
        # adjacent to its heading; the second has no declared position, so only its
        # presence is checked. A paragraph that exists but drifted to another heading is a
        # failure, because that is exactly the silent breakage this guard is for.
        after = r.get("after")
        if not after:
            continue
        para = '<p><a href="%s"><strong>%s</strong></a></p>' % (href, r.get("label") or r["from"])
        pos = text.find(para)
        if pos == -1:
            continue          # inline link: presence already checked above
        end = pos + len(para)
        nxt = text.find("<", end)
        if nxt == -1:
            missing.append((r, "injected paragraph has nothing after it"))
            continue
        close = text.find(">", nxt)
        heading = re.sub(r"<[^>]+>", " ", text[close + 1:close + 400]).strip()
        want = re.sub(r"<[^>]+>", "", after).strip()
        if want not in heading:
            missing.append((r, "injected link sits before %r, not before a block holding %r"
                            % (heading[:40], want[:40])))
    print("injected links in the manifest: %d" % len(rows))
    for r, why in missing:
        print("FAIL %s (%s) -> %s : %s" % (r["spec"], r["from"], r["target"], why))
    if missing:
        print("%d injected link(s) missing" % len(missing))
        sys.exit(1)
    print("all injected links present")


if __name__ == "__main__":
    main()
