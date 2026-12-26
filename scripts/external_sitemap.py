#!/usr/bin/env python3
"""The cross-host sitemap is generated from the live source, never written by hand.

`sitemap-external.xml` lists YES999's URLs so Search Console can be asked whether a sitemap
served from a domain we own gets read where the nxeg.github.io path does not. Written by hand
on 26 Dec 2026 it matched the source by luck: the eight pages published that morning happened
to land before the file was built, and the next publish would have left it stale in silence.

  --write   rebuild the file from the live sitemap
  --check   compare and fail, naming every URL that is missing or extra

A number that differs is not a finding; the URL that differs is.
"""
import argparse
import re
import sys
import urllib.request

SOURCE = "https://nxeg.github.io/yes999-coupons/sitemap.xml"
TARGET = "sitemap-external.xml"
PREFIX = "https://nxeg.github.io/yes999-coupons/"


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "prayer-external-sitemap/1.0"})
    with urllib.request.urlopen(req, timeout=40) as r:
        return r.read().decode("utf-8", "replace")


def locs(xml):
    return re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", xml)


def lastmods(xml):
    return dict(re.findall(r"<loc>\s*([^<\s]+)\s*</loc>\s*<lastmod>([^<]*)</lastmod>", xml))


def build(src):
    urls = locs(src)
    lm = lastmods(src)
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for u in urls:
        if not u.startswith(PREFIX):
            continue
        out.append("  <url><loc>%s</loc><lastmod>%s</lastmod></url>" % (u, lm.get(u, "")))
    out.append("</urlset>")
    return "\n".join(out) + "\n", [u for u in urls if u.startswith(PREFIX)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--source", default=SOURCE)
    ap.add_argument("--target", default=TARGET)
    a = ap.parse_args()
    src = fetch(a.source)
    text, urls = build(src)
    if a.write:
        open(a.target, "w", encoding="utf-8").write(text)
        print("external sitemap: %d URL(s) written to %s" % (len(urls), a.target))
        return 0
    try:
        have = set(locs(open(a.target, encoding="utf-8").read()))
    except FileNotFoundError:
        print("FAIL: %s is missing" % a.target)
        return 1
    want = set(urls)
    missing = sorted(want - have)
    extra = sorted(have - want)
    for u in missing:
        print("FAIL: missing from the sitemap: %s" % u)
    for u in extra:
        print("FAIL: in the sitemap but not in the source: %s" % u)
    print("external sitemap: %d URL(s) in the source, %d in the file, %d missing, %d extra"
          % (len(want), len(have), len(missing), len(extra)))
    return 1 if (missing or extra) else 0


if __name__ == "__main__":
    sys.exit(main())
