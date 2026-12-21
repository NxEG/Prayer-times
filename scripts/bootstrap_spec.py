#!/usr/bin/env python3
"""Write a unit's spec manifest from its published page.

The guards compare a page against the item list in data/specs/<slug>.json. Units
published before that file existed have no manifest, so the guard would refuse to
touch them until someone authors a full spec. This reads the cards off the page and
writes the item list, which is enough for the count and quote checks. It does not
pretend to be the builder's spec: only the items are filled in.
"""
import html as H
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'data', 'specs')

def un(t):
    return H.unescape(re.sub(r'<[^>]+>', '', t)).strip()

def bootstrap(slug):
    page = os.path.join(ROOT, 'blog', '%s.html' % slug)
    src = open(page, encoding='utf-8').read()
    a = src.find('<ol class="adhk">')
    if a < 0:
        return 0
    ol = src[a:src.find('</ol>', a)]
    cards = re.findall(r'<li><p class="dt">(.*?)</p>(?:<p class="cnt">(.*?)</p>)?<p class="rf">(.*?)</p></li>', ol, re.S)
    items = [{"n": i + 1, "text": un(t), "when": un(c or ""), "ref": un(r)} for i, (t, c, r) in enumerate(cards)]
    if not items:
        return 0
    os.makedirs(OUT, exist_ok=True)
    json.dump({"slug": slug, "items": items, "bootstrap": True},
              open(os.path.join(OUT, '%s.json' % slug), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return len(items)

if __name__ == '__main__':
    slugs = sys.argv[1:]
    if not slugs:
        slugs = [f[:-5] for f in sorted(os.listdir(os.path.join(ROOT, 'blog')))
                 if f.endswith('.html') and not os.path.exists(os.path.join(OUT, f[:-5] + '.json'))]
    for s in slugs:
        n = bootstrap(s)
        print('%-32s %s' % (s, '%d items' % n if n else 'no cards, skipped'))
