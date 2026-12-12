#!/usr/bin/env python3
"""cities.xml is derived from cities-meta.json, never hand-maintained.

Run: python3 scripts/build_cities_sitemap.py

The slug list comes from scripts/cities-meta.json - the same file the city pages
are built from - and each lastmod comes from that page's own JSON-LD
dateModified, falling back to its last commit date and then to today in Riyadh.
A new city therefore cannot appear as a page and be missing from the sitemap,
which is exactly how Bish ended up in cities.xml and not in the duplicate
cities-prayertimes-sitemap.xml for 14 hours. That duplicate is deleted: it was
never advertised in robots.txt and Search Console never listed it.
"""
import datetime
import json
import os
import re
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://prayertimessaudi.com"
META = json.load(open(os.path.join(ROOT, "scripts", "cities-meta.json"), encoding="utf-8"))
NOW = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=3)))  # Asia/Riyadh
TODAY = NOW.strftime("%Y-%m-%d")


def page_modified(rel):
    """The page's own JSON-LD dateModified: the page is the source of truth."""
    try:
        with open(os.path.join(ROOT, rel), encoding="utf-8", errors="replace") as fh:
            m = re.search(r'"dateModified"\s*:\s*"([0-9]{4}-[0-9]{2}-[0-9]{2})"', fh.read())
        return m.group(1) if m else None
    except OSError:
        return None


def git_date(rel):
    try:
        out = subprocess.run(["git", "log", "-1", "--format=%ad", "--date=short", "--", rel],
                             cwd=ROOT, capture_output=True, text=True, timeout=20).stdout.strip()
        return out or None
    except Exception:
        return None


rows = []
missing = []
for slug in sorted(META):
    rel = "prayer-times-%s.html" % slug
    if not os.path.exists(os.path.join(ROOT, rel)):
        missing.append(slug)
        continue
    lm = page_modified(rel) or git_date(rel) or TODAY
    rows.append((slug, lm))

body = "".join('<url><loc>%s/%s</loc><lastmod>%s</lastmod></url>\n'
               % (SITE, "prayer-times-%s.html" % slug, lm) for slug, lm in rows)
xml = ('<?xml version="1.0" encoding="UTF-8"?>\n'
       '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
       + body + '</urlset>\n')
out = os.path.join(ROOT, "cities.xml")
old = open(out, encoding="utf-8").read() if os.path.exists(out) else ""
if xml != old:
    open(out, "w", encoding="utf-8").write(xml)
    print("cities.xml rewritten: %d cities" % len(rows))
else:
    print("cities.xml already current: %d cities" % len(rows))
if missing:
    print("in cities-meta.json but no page: %s" % ", ".join(missing))
