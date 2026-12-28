#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A page that was published before and is gone now is a 404 Google keeps sending people to.

Why this exists: on 28 Dec 2026 a search result pointed at
`/prayer-times-al-dawadmi.html` and the site answered 404. That one turned out never to
have existed (the city's slug is `al-dawadimi`), but the check that would have caught a
real removal did not exist either, and nobody was measuring from Google's side: every
guard on this site reads the repo, and the repo cannot miss a file it no longer has.

What it reads: every page path that was ever added in this repository's history, minus the
paths present in the working tree. A path in that difference is a page that was published
and is no longer there - a 404 for anyone who has the old URL, including Google.

  python3 scripts/check_published_urls.py          # names every page that went missing
  python3 scripts/check_published_urls.py --list   # also prints what it counted

A path listed in `data/url-redirects.json` is not a 404: it answers with a redirect, and
that file is the only accepted answer. Deleting a page is never the fix; redirecting it is.
"""
import argparse
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGES = ("prayer-times-*.html", "blog/*.html", "*.html")
REDIRECTS = os.path.join(ROOT, "data", "url-redirects.json")


def ever_added():
    out = subprocess.run(
        ["git", "-C", ROOT, "log", "--all", "--diff-filter=A", "--name-only",
         "--pretty=format:", "--"] + list(PAGES),
        capture_output=True, text=True, check=True).stdout
    return {l.strip() for l in out.splitlines() if l.strip().endswith(".html")}


def present():
    return {os.path.relpath(os.path.join(d, f), ROOT)
            for pat in PAGES for d, _, fs in os.walk(os.path.join(ROOT, os.path.dirname(pat)))
            for f in fs if f.endswith(".html")}


def redirected():
    if not os.path.exists(REDIRECTS):
        return {}
    import json
    doc = json.load(open(REDIRECTS, encoding="utf-8"))
    return {k.lstrip("/"): v for k, v in doc.items()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", action="store_true", help="print what was counted")
    a = ap.parse_args()
    added, have, red = ever_added(), present(), redirected()
    missing = sorted(p for p in added - have if p not in red)
    if a.list:
        print("counted %d page(s) ever added, %d present, %d redirect(s), %d missing"
              % (len(added), len(have), len(red), len(missing)))
    for p in missing:
        print("MISSING: /%s was published before and is not in the tree (a 404 for its old "
              "URL). Restore it, or add it to data/url-redirects.json with where it went." % p)
    if not missing:
        print("no published page is missing: %d page(s) ever added, %d present, %d redirected"
              % (len(added), len(have), len(red)))
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
