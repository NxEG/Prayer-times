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


def _spec_by_exec(path):
    """Run a spec with unit.build stubbed out, and return the dict it would have built."""
    import types
    captured = {}
    stub = types.ModuleType("unit")

    def build(spec):
        captured.update(spec)
        return "stub"

    stub.build = build
    old = sys.modules.get("unit")
    sys.modules["unit"] = stub
    try:
        code = compile(open(path, encoding="utf-8").read(), path, "exec")
        exec(code, {"__name__": "__spec__", "__file__": path})
    except Exception:
        return None
    finally:
        if old is not None:
            sys.modules["unit"] = old
        else:
            sys.modules.pop("unit", None)
    return captured or None


def every_spec_is_readable():
    """No spec may be invisible to this guard.

    A spec whose dict cannot be read contributes no row, so "0 broken links" could mean
    "nothing was checked". On 28 Dec 2026 the three new units were invisible because their
    dicts are built with a function call and ast.literal_eval refused them; the manifest said
    32 rows and every link was fine — for 32 of 35 units.
    """
    missing = []
    for f in sorted(glob.glob(os.path.join(ROOT, "tools", "specs", "u*.py"))):
        tree = ast.parse(open(f, encoding="utf-8").read())
        spec = None
        for node in tree.body:
            if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", None) == "S":
                try:
                    spec = ast.literal_eval(node.value)
                except ValueError:
                    spec = _spec_by_exec(f)
        if spec is None:
            missing.append(os.path.basename(f))
    return missing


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
                    # A spec that computes its strings at build time (the religious-text units
                    # slice them from the source file) is not a literal, so ast cannot read it.
                    # Running it with the builder stubbed out gives the same dict without
                    # writing a page. Without this, every such spec's in-link was invisible to
                    # the manifest and its page stopped rebuilding (adhkar-mawlud and
                    # ruqya-sharia, 28 Dec 2026).
                    spec = _spec_by_exec(f)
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
    blind = every_spec_is_readable()
    if blind:
        print("FAIL: %d spec(s) cannot be read into the in-link manifest, so their links are "
              "not checked at all: %s" % (len(blind), ", ".join(blind)))
        return 1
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
