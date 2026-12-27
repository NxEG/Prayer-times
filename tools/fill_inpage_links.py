#!/usr/bin/env python3
"""Move each published in-page link paragraph into its spec as inpage_links.

The page is the truth: the href and the bold label are read out of the committed HTML, not
typed by hand, so the tuple cannot drift from what is published.
"""
import os
import re
import sys

ROOT = "/home/sandbox/pt-clean"
SPECS = os.path.join(ROOT, "tools", "specs")
LINK = re.compile(r'<p><a href="(/blog/[^"]+)"><strong>([^<]+)</strong></a></p>')

TARGETS = {
    "u10.py": "adhkar-safar",
    "u33.py": "adhkar-hamm-karb",
    "u28.py": "athkar-sabah-masaa",
    "u40.py": "adua-mayyit",
}

write = "--write" in sys.argv
for spec_name, slug in sorted(TARGETS.items()):
    page = os.path.join(ROOT, "blog", slug + ".html")
    html = open(page, encoding="utf-8").read()
    # only the paragraphs that sit between </ol> and the how-to heading
    body = html.rsplit("</ol>", 1)[1].split("<h2>", 1)[0] if "</ol>" in html else ""
    links = LINK.findall(body)
    path = os.path.join(SPECS, spec_name)
    text = open(path, encoding="utf-8").read()
    has = "inpage_links" in text
    print("%-8s %-24s published links=%d  spec has=%s" % (spec_name, slug, len(links), has))
    for href, label in links:
        print("    %s  %s" % (href, label))
    if not links or has:
        continue
    if not write:
        continue
    line = ' "inpage_links": [%s],\n' % ", ".join(
        '("%s", "%s")' % (h, t) for h, t in links)
    m = re.search(r'^[^\n]*["\']date_modified["\'][^\n]*\n', text, re.M)
    if not m:
        sys.exit("%s has no date_modified line to anchor on" % spec_name)
    text = text[:m.end()] + line + text[m.end():]
    open(path, "w", encoding="utf-8").write(text)
    print("    wrote inpage_links")
