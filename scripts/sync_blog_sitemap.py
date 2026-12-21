#!/usr/bin/env python3
"""Keep articles.xml in step with the pages under /blog/.

Run: python3 scripts/sync_blog_sitemap.py

articles.xml used to be maintained by hand, so a new article could go live and
never enter the sitemap unless someone remembered to add it. This script derives
the blog entries from the files: every indexable page under blog/ gets an entry,
and its lastmod comes from the page's own JSON-LD dateModified (falling back to
datePublished, then to the last commit that touched the file). Pages marked
noindex and the template are skipped. Entries for other sections of the site are
left exactly as they are.
"""
import os
import re
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://prayertimessaudi.com"
XML = os.path.join(ROOT, "articles.xml")
ENTRY = re.compile(r"<url><loc>([^<]*)</loc><lastmod>([0-9-]*)</lastmod></url>")


def page_date(path):
    """The page's own last-change date: dateModified, then datePublished, then git."""
    s = open(path, encoding="utf-8").read()
    for key in ("dateModified", "datePublished"):
        m = re.search(r'"%s":\s*"(\d{4}-\d{2}-\d{2})' % key, s)
        if m:
            return m.group(1), key
    out = subprocess.run(["git", "log", "-1", "--format=%ad", "--date=short", "--", path],
                         cwd=ROOT, capture_output=True, text=True).stdout.strip()
    return (out or ""), "git"


def indexable(path):
    s = open(path, encoding="utf-8").read()
    if re.search(r'<meta[^>]*name="robots"[^>]*content="[^"]*noindex', s):
        return False
    t = re.search(r"<title>(.*?)</title>", s, re.S)
    return "قالب" not in (t.group(1) if t else "")


def _sync_one(rel, out, known, added, updated, skipped, allow_add=True):
    path = os.path.join(ROOT, rel)
    if not indexable(path):
        skipped.append(rel)
        return
    loc = f"{SITE}/{rel}"
    date, source = page_date(path)
    if not date:
        print(f"no date for {rel}, left alone")
        return
    if loc not in known:
        # a root page is only refreshed, never added: the static pages belong to
        # sitemap.xml, and listing them twice would just make noise
        if allow_add:
            out.append((loc, date))
            added.append((rel, date, source))
        return
    for i, (l, d) in enumerate(out):
        if l == loc and d != date:
            out[i] = (loc, date)
            updated.append((rel, d, date, source))


def main():
    xml = open(XML, encoding="utf-8").read()
    entries = ENTRY.findall(xml)
    known = {loc for loc, _ in entries}
    out = list(entries)
    added, updated, skipped = [], [], []

    # root pages (hijri-converter, zakat, qibla, tasbih...) carry dateModified too,
    # and their lastmod used to be left alone forever while the page moved
    for name in sorted(os.listdir(ROOT)):
        if name.endswith(".html"):
            _sync_one(name, out, known, added, updated, skipped, allow_add=False)
    for name in sorted(os.listdir(os.path.join(ROOT, "blog"))):
        if not name.endswith(".html"):
            continue
        _sync_one("blog/" + name, out, known, added, updated, skipped)

    if not added and not updated:
        print(f"articles.xml already current: {len(out)} entries, {len(skipped)} skipped")
        return

    body = "\n".join(f"<url><loc>{l}</loc><lastmod>{d}</lastmod></url>" for l, d in out)
    head = xml.split("<urlset", 1)[0] + '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
    open(XML, "w", encoding="utf-8").write(head + "\n" + body + "\n</urlset>\n")
    for rel, date, source in added:
        print(f"added {rel} lastmod {date} (from {source})")
    for rel, old, new, source in updated:
        print(f"lastmod {rel}: {old} -> {new} (from {source})")
    print(f"articles.xml now {len(out)} entries")


if __name__ == "__main__":
    main()
