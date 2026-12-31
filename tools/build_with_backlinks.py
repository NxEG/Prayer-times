#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build the units you name, then every page that links to them.

A unit's title is written on the pages that link to it, so changing the title changes those
pages too. On 31 Dec 2026 adhkar-rad-barq was re-sourced and retitled; the unit was rebuilt
and the page that links to it (adhkar-riyah-matar) was not, so the published site kept the
old title and the build check failed on it.

  python3 tools/build_with_backlinks.py adhkar-rad-barq

Builds that unit, then rebuilds the spec whose slug matches the page named in its `inlink`
field. Prints what it built.
"""
import glob
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPECS = os.path.join(ROOT, "tools", "specs")
SLUG = re.compile(r"""['"]slug['"]\s*:\s*['"]([^'"]+)['"]""")
INLINK = re.compile(r"""['"]inlink['"]\s*:\s*['"]blog/([^'"]+)\.html['"]""")


def spec_for(slug):
    for f in sorted(glob.glob(os.path.join(SPECS, "u*.py"))):
        src = open(f, encoding="utf-8").read()
        m = SLUG.search(src)
        if m and m.group(1) == slug:
            return f, src
    return None, None


def build(slug, seen):
    if slug in seen:
        return
    seen.add(slug)
    f, src = spec_for(slug)
    if not f:
        print("no spec for %s" % slug)
        return
    subprocess.run([sys.executable, f], cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
    print("built %s (%s)" % (slug, os.path.basename(f)))
    link = INLINK.search(src)
    if link:
        build(link.group(1), seen)


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    seen = set()
    for slug in sys.argv[1:]:
        build(slug, seen)
    print("%d unit(s) built, in-links included" % len(seen))
    return 0


if __name__ == "__main__":
    sys.exit(main())
