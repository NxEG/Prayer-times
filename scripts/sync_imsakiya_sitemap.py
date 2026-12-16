#!/usr/bin/env python3
"""Keep ramadan-1448.xml in step with the imsakiyya pages on disk.

The map used to be edited by hand whenever a city page was added, so its lastmod
could drift from the page's own dateModified and a new city could go live without
ever entering the map. This derives the entries from the files: every city page
ramadan-imsakiya-<slug>.html gets an entry whose lastmod is that page's own
dateModified, new pages are appended, and existing entries are never removed.

The hub ramadan-imsakiya.html is deliberately NOT listed here. One URL belongs in
one sitemap: the hub already lives in articles.xml, where its lastmod matches the
page, and listing it twice was the only cross-map duplicate on the site (16 Dec 2026).
"""
import io
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://prayertimessaudi.com"
XML = os.path.join(ROOT, "ramadan-1448.xml")


def page_date(path):
    s = io.open(path, encoding="utf-8").read()
    m = re.search(r'"dateModified"\s*:\s*"(\d{4}-\d{2}-\d{2})"', s)
    return m.group(1) if m else None


def main():
    pages = {}
    for name in sorted(os.listdir(ROOT)):
        # city pages only: ramadan-imsakiya-<slug>.html. The bare hub stays in articles.xml.
        if not (name.startswith("ramadan-imsakiya-") and name.endswith(".html")):
            continue
        d = page_date(os.path.join(ROOT, name))
        if d:
            pages[f"{SITE}/{name}"] = d
    if not pages:
        print("no imsakiyya pages found")
        return
    s = io.open(XML, encoding="utf-8").read()
    orig = s
    for url, d in pages.items():
        pat = re.compile(r"(<url><loc>%s</loc><lastmod>)[0-9-]*(</lastmod></url>)" % re.escape(url))
        if pat.search(s):
            s = pat.sub(lambda m: m.group(1) + d + m.group(2), s)
        else:
            s = s.replace("</urlset>", f"<url><loc>{url}</loc><lastmod>{d}</lastmod></url>\n</urlset>", 1)
            print("added", url)
    if s != orig:
        io.open(XML, "w", encoding="utf-8").write(s)
        print("ramadan-1448.xml updated:", s.count("<loc>"), "urls")
    else:
        print("ramadan-1448.xml already current:", s.count("<loc>"), "urls")


if __name__ == "__main__":
    main()
