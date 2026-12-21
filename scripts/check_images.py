#!/usr/bin/env python3
"""Every local image a page references must exist in the repo.

A page can go live with a broken <img> and nothing else notices: the sitemap
check only reads XML, and the dateModified guard only reads dates. This walks
the site's own HTML and fails when a local image path has no file behind it.
"""
import os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# default: every page on the site (used when run by hand). The push guard passes
# the pages this batch touched, so a legacy broken reference elsewhere cannot
# block publishing while it is being fixed.
argv = [a for a in sys.argv[1:] if a.endswith('.html')]
if argv:
    PAGES = argv
else:
    PAGES = []
    for d in ('.', 'blog'):
        for f in sorted(os.listdir(os.path.join(ROOT, d))):
            if f.endswith('.html'):
                PAGES.append(os.path.join(d, f) if d != '.' else f)

# content= matters as much as src=: og:image and twitter:image are what a link
# preview shows, and a broken one is invisible on the page itself.
REF = re.compile(r'''(?:src|href|content)\s*=\s*["']([^"'#?]+)["']''')
SKIP = ('http://', 'https://', '//', 'data:', 'mailto:', 'tel:', '#', 'javascript:')

missing = []
for rel in PAGES:
    path = os.path.join(ROOT, rel)
    try:
        html = open(path, encoding='utf-8').read()
    except OSError:
        continue
    for ref in REF.findall(html):
        if ref.startswith(SKIP):
            continue
        if not re.search(r'\.(jpe?g|png|webp|svg|gif|avif)$', ref, re.I):
            continue
        target = ref.lstrip('/')
        if not os.path.exists(os.path.join(ROOT, target)):
            missing.append((rel, ref))

if missing:
    for page, ref in missing[:20]:
        print("MISSING IMAGE: %s -> %s" % (page, ref))
    print("check_images: %d missing image reference(s)" % len(missing))
    sys.exit(1)
print("check_images: all local image references resolve (%d pages)" % len(PAGES))
