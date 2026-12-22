#!/usr/bin/env python3
"""Fail loudly if a sitemap is malformed or a URL that must be listed has vanished.

Why this exists: on 16 Dec 2026 a publishing run rewrote sitemap.xml from a stale
template, dropping the XML declaration and the closing tag (so the file was no longer
valid XML) and silently removing privacy-policy, terms-of-use, photo-credits and the
monthly calendar hub. The site kept serving the broken file. This check runs in the
nightly workflow so the same loss fails the run instead of passing unnoticed.
"""
import os
import re
import sys
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NS = "{http://www.sitemaps.org/schemas/sitemap/0.9}"

# every sitemap must parse, and these static pages must stay listed in sitemap.xml
REQUIRED = [
    "/", "/prayer-times-saudi-arabia.html", "/blog.html", "/privacy-policy.html",
    "/terms-of-use.html", "/photo-credits.html", "/monthly-prayer-times-pdf.html",
]
# the retired duplicate calendar page must never be advertised
FORBIDDEN = ["/prayer-times-monthly-pdf.html"]

def main():
    bad = []
    seen = {}
    for name in ("sitemap.xml", "articles.xml", "cities.xml", "ramadan-1448.xml"):
        p = os.path.join(ROOT, name)
        if not os.path.exists(p):
            continue
        try:
            tree = ET.parse(p)
        except ET.ParseError as e:
            bad.append(f"{name}: not valid XML ({e})")
            continue
        locs = [e.text for e in tree.getroot().iter(NS + "loc")]
        print(f"{name}: {len(locs)} urls")
        # one URL belongs in one sitemap. On 16 Dec 2026 ramadan-imsakiya.html was
        # listed in both articles.xml and ramadan-1448.xml; that must fail the run.
        for l in set(locs):
            if l in seen:
                bad.append(f"{l} is listed in both {seen[l]} and {name}")
            else:
                seen[l] = name

        # lastmod must agree with the page's own dateModified: a publishing run once
        # moved a page's date and left the sitemap behind, and nothing caught it.
        for e in tree.getroot().findall(NS + "url"):
            loc = e.findtext(NS + "loc") or ""
            lm = (e.findtext(NS + "lastmod") or "").strip()
            if not lm or not loc.startswith("https://prayertimessaudi.com"):
                continue
            rel = loc.replace("https://prayertimessaudi.com/", "") or "index.html"
            page = os.path.join(ROOT, rel)
            if not os.path.isfile(page):
                bad.append(f"{name}: {loc} is listed but the file does not exist")
                continue
            m = re.search(r'"dateModified"\s*:\s*"([0-9-]{10})"', open(page, encoding="utf-8").read())
            if m and m.group(1) != lm:
                bad.append(f"{name}: {loc} lastmod {lm} but the page says dateModified {m.group(1)}")
        if name == "sitemap.xml":
            paths = {l.replace("https://prayertimessaudi.com", "") for l in locs}
            for r in REQUIRED:
                if r not in paths:
                    bad.append(f"sitemap.xml is missing {r}")
            for f in FORBIDDEN:
                if f in paths:
                    bad.append(f"sitemap.xml advertises the retired page {f}")
    if bad:
        for b in bad:
            print("FAIL:", b)
        sys.exit(1)
    print("sitemaps ok")

if __name__ == "__main__":
    main()
