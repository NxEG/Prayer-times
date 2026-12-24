#!/usr/bin/env python3
"""One slug, one spec. A spec without a publish date does not build.

Why this exists: on 24 Dec 2026 the repo held three pairs of specs sharing a slug
(`adhkar-taam-sharab` u1/u36, `adhkar-kusuf-hilal` u11/u35, `adhkar-itas` u31/u38), and the
older copy of each had no `date_published`. Building from the stale copy would rewrite a live
page with older content and an older date, and nothing would complain: the page renders, the
sitemap still lists it, and the only symptom is that the site went backwards.

The archived copies live in `tools/specs/_archive/` and are not built, so they are not
checked here. They stay because the links they injected into live pages are still tracked.
"""
import ast
import collections
import glob
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load(path):
    tree = ast.parse(open(path, encoding="utf-8").read())
    for node in tree.body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", None) == "S":
            try:
                return ast.literal_eval(node.value)
            except ValueError:
                return None
    return None


def main():
    specs = {}
    for f in sorted(glob.glob(os.path.join(ROOT, "tools", "specs", "u*.py"))):
        spec = load(f)
        if spec is None:
            print("FAIL %s: no literal S dict" % os.path.basename(f))
            continue
        specs[os.path.basename(f)] = spec
    by_slug = collections.defaultdict(list)
    for name, spec in specs.items():
        by_slug[spec.get("slug")].append(name)
    problems = []
    for slug, names in by_slug.items():
        if len(names) > 1:
            problems.append("slug %r is declared by %s" % (slug, ", ".join(names)))
    for name, spec in specs.items():
        if not spec.get("date_published"):
            problems.append("%s has no date_published" % name)
    print("specs: %d · distinct slugs: %d" % (len(specs), len(by_slug)))
    for p in problems:
        print("FAIL " + p)
    if problems:
        print("%d spec problem(s)" % len(problems))
        sys.exit(1)
    print("every slug has exactly one spec, and every spec has a publish date")


if __name__ == "__main__":
    main()
