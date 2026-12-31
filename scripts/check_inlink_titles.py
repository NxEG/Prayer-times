#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A page that links to a unit must print that unit's current title.

Why this exists: on 31 Dec 2026 `adhkar-rad-barq` was re-sourced and its title changed from
«أذكار الرعد والبرق PDF: ثلاثة نصوص بتخريجها» to «أذكار الرعد PDF: ما يقال عند سماع الرعد
بتخريجه». The unit was rebuilt; the page that links to it, `adhkar-riyah-matar`, was not, so
it kept the old title in its in-link and the build check failed on the published site.

A title does not belong to its unit alone: every page that writes it carries it too. So the
label a spec declares for its in-link is checked against the page that is supposed to show
it, and a mismatch fails by name.
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SLUG = re.compile(r"""['"]slug['"]\s*:\s*['"]([^'"]+)['"]""")
TITLE = re.compile(r"""['"]title['"]\s*:\s*['"]([^'"]+)['"]""")
INLINK = re.compile(r"""['"]inlink['"]\s*:\s*['"]([^'"]+)['"]""")
LABEL = re.compile(r"""['"]inlink_label['"]\s*:\s*['"]([^'"]+)['"]""")


def specs():
    out = []
    for f in sorted(glob.glob(os.path.join(ROOT, "tools", "specs", "u*.py"))):
        src = open(f, encoding="utf-8").read()
        slug = SLUG.search(src)
        link = INLINK.search(src)
        if not slug or not link:
            continue
        title = TITLE.search(src)
        label = LABEL.search(src)
        out.append({
            "slug": slug.group(1),
            "inlink": link.group(1).lstrip("/"),
            "label": (label.group(1) if label else (title.group(1) if title else None)),
        })
    return out


def main():
    fails, checked = [], 0
    for s in specs():
        if not s["label"]:
            continue
        page = os.path.join(ROOT, s["inlink"])
        if not os.path.exists(page):
            fails.append("%s: the in-link page %s does not exist" % (s["slug"], s["inlink"]))
            continue
        html = open(page, encoding="utf-8").read()
        checked += 1
        if "<strong>%s</strong>" % s["label"] not in html:
            fails.append("%s: %s does not print its title «%s» — rebuild that page"
                         % (s["slug"], s["inlink"], s["label"]))
    for f in fails:
        print("FAIL: " + f)
    if fails:
        return 1
    print("in-link titles ok: %d link(s) print the unit's current title" % checked)
    return 0


if __name__ == "__main__":
    sys.exit(main())
