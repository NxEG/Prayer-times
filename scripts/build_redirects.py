#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Write one small page for every old URL in data/url-redirects.json.

Why this exists: on 28 Dec 2026 a search result pointed at
`/prayer-times-al-dawadmi.html` and the site answered 404. The city's slug is
`al-dawadimi`, so the URL never existed - but a visitor who lands on it should reach the
city, not an error page. GitHub Pages has no server-side redirects, so the redirect is a
page: meta refresh 0 plus a canonical link to the target, and a plain link for anyone whose
browser ignores the refresh.

The list is closed. A path that is not a key here gets the site's ordinary 404; nothing is
redirected to the homepage, because a blanket redirect hides a broken link instead of
answering it. Each generated page carries noindex: it exists to move a visitor, not to rank.

Run before the guards:
  python3 scripts/build_redirects.py
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIST = os.path.join(ROOT, "data", "url-redirects.json")
SITE = "https://prayertimessaudi.com"

PAGE = """<!doctype html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>انتقلت الصفحة</title>
<link rel="canonical" href="{site}{target}">
<meta name="robots" content="noindex, follow">
<meta http-equiv="refresh" content="0; url={site}{target}">
<style>body{{font-family:system-ui,-apple-system,"Segoe UI",Tahoma,sans-serif;max-width:32rem;margin:4rem auto;padding:0 1.2rem;line-height:1.8;color:#1f2937}}a{{color:#0f766e}}</style>
</head>
<body>
<h1>انتقلت هذه الصفحة</h1>
<p>عنوان هذه الصفحة صار: <a href="{site}{target}">{site}{target}</a></p>
<p>إن لم ينتقل المتصفح تلقائيًا فاضغط الرابط أعلاه.</p>
</body>
</html>
"""


def main():
    if not os.path.exists(LIST):
        print("no %s: nothing to build" % LIST)
        return 0
    doc = json.load(open(LIST, encoding="utf-8"))
    written = 0
    for src, target in doc.items():
        path = os.path.join(ROOT, src.lstrip("/"))
        if not target.startswith("/"):
            print("REFUSED: %s -> %s: the target must be a path on this site" % (src, target))
            return 2
        if os.path.exists(os.path.join(ROOT, target.lstrip("/"))) is False:
            print("REFUSED: %s -> %s: the target page does not exist" % (src, target))
            return 2
        os.makedirs(os.path.dirname(path) or ROOT, exist_ok=True)
        open(path, "w", encoding="utf-8").write(PAGE.format(site=SITE, target=target))
        written += 1
    print("redirects: %d page(s) written from %s" % (written, os.path.relpath(LIST, ROOT)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
