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
import re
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


def ignored(paths):
    """Paths git itself calls build output. The list is .gitignore's, never a hand copy:
    a hand-written exception list is one forgotten entry away from failing on a clean clone."""
    if not paths:
        return set()
    r = subprocess.run(["git", "-C", ROOT, "check-ignore", "--stdin"],
                       input="\n".join(paths), capture_output=True, text=True)
    return {l.strip() for l in r.stdout.splitlines() if l.strip()}


def sitemap_paths():
    """Every URL the site declares in a sitemap, as repo-relative paths."""
    out = set()
    for d, _, fs in os.walk(ROOT):
        if ".git" in d.split(os.sep):
            continue
        for f in fs:
            if not f.endswith(".xml"):
                continue
            try:
                t = open(os.path.join(d, f), encoding="utf-8", errors="replace").read()
            except OSError:
                continue
            for loc in re.findall(r"<loc>\s*([^<]+?)\s*</loc>", t):
                path = loc.split("://", 1)[-1]
                path = path.split("/", 1)[1] if "/" in path else ""
                out.add(path.lstrip("/").split("?")[0])
    return out


def linked_anywhere(paths):
    """A declared build-output page that some other page links to is not build output: it is
    a page people can reach, so it stays in the count."""
    if not paths:
        return set()
    hits = set()
    needle = {p: p for p in paths}
    for d, _, fs in os.walk(ROOT):
        if ".git" in d.split(os.sep) or os.sep + "tools" in d:
            continue
        for f in fs:
            if not f.endswith(".html"):
                continue
            try:
                t = open(os.path.join(d, f), encoding="utf-8", errors="replace").read()
            except OSError:
                continue
            for p in needle:
                if p in hits:
                    continue
                if ('/' + p) in t or ('"' + p) in t:
                    hits.add(p)
    return hits


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", action="store_true", help="print what was counted")
    a = ap.parse_args()
    added, have, red = ever_added(), present(), redirected()
    candidates = sorted(p for p in added - have if p not in red)
    # Build output that git already ignores is not a page source. It is still checked before
    # it is excused: a sitemap entry or an internal link would mean people can reach it, and
    # then it is a real page and stays in the count.
    declared = ignored(candidates)
    in_sitemap, linked = sitemap_paths(), linked_anywhere(declared)
    excluded = {p for p in declared if p not in in_sitemap and p not in linked}
    missing = [p for p in candidates if p not in excluded]
    if a.list:
        for p in sorted(excluded):
            print("excluded: /%s - build output, declared in .gitignore" % p)
    for p in missing:
        why = ""
        if p in in_sitemap:
            why = " (it is in a sitemap, so it is not build output)"
        elif p in linked:
            why = " (another page links to it, so it is not build output)"
        print("MISSING: /%s was published before and is not in the tree (a 404 for its old "
              "URL). Restore it, or add it to data/url-redirects.json with where it went.%s"
              % (p, why))
    print("published-urls: %d checked · %d excluded as declared build output · %d missing"
          % (len(added), len(excluded), len(missing)))
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
