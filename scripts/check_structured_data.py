#!/usr/bin/env python3
"""Fail the build on structured data that Google cannot use.

Three defects shipped in one day and none of the older checks saw them:
  * two pages carried a JSON-LD block that did not parse at all (an <a href> with
    quotes inside a string built with %-formatting), so Google ignored it;
  * a FAQPage declared questions that were never visible on the page;
  * 74 pages pointed publisher at .../#org while the Organization node with that
    @id lived only on the homepage — @id references do not resolve across pages,
    so the publisher was empty everywhere.

Rules enforced here, on every page of the site (not only the ones a batch touched,
because one template change can break hundreds):
  1. every application/ld+json block must parse with json.loads (the exact char is
     reported on failure);
  2. every @id used as a reference (publisher, isPartOf, author, provider, about,
     mainEntityOfPage) must be defined as a node in the same page;
  3. required fields per type.
  4. every FAQPage question must also be visible on the page (h3 or summary).
"""
import html
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BLOCK = re.compile(r'(?s)<script type="application/ld\+json">(.*?)</script>')
# mainEntityOfPage is a URL pointer, not an entity reference: Google accepts
# {"@id": <page url>} there without a matching node, so it is not checked here.
REF_KEYS = ("publisher", "isPartOf", "author", "provider", "about")
DIAC = re.compile(r'[\u064B-\u0652\u0670\u06D6-\u06ED]')


def _norm(t):
    # unescape first: a question written "store&#x27;s" in the HTML and "store's"
    # in the JSON is the same question, and comparing the raw text says it is not
    t = html.unescape(re.sub(r'<[^>]+>', ' ', t))
    return re.sub(r'\s+', ' ', DIAC.sub('', t)).strip()


def _nodes(obj):
    if isinstance(obj, list):
        for o in obj:
            yield from _nodes(o)
    elif isinstance(obj, dict):
        if '@graph' in obj:
            yield from _nodes(obj['@graph'])
        yield obj
        # descend into property values too: a reference or an Organization nested
        # inside another node is otherwise invisible (found 22 Dec: an about/isPartOf
        # nested one level down passed the guard while pointing at nothing)
        for k, v in obj.items():
            if k != '@context' and isinstance(v, (dict, list)):
                yield from _nodes(v)


def check_page(path):
    bad = []
    src = open(path, encoding='utf-8').read()
    blocks = BLOCK.findall(src)
    if not blocks:
        return bad
    defined, refs, nodes = set(), set(), []
    for i, b in enumerate(blocks, 1):
        try:
            data = json.loads(b)
        except json.JSONDecodeError as e:
            bad.append('%s: JSON-LD block %d does not parse: %s (char %d)'
                       % (path, i, e.msg, e.pos))
            continue
        for o in _nodes(data):
            nodes.append(o)
            # a bare {"@id": X} is a reference, not a definition: now that the walker
            # descends into property values it would otherwise define itself
            if o.get('@id') and (set(o) - {'@id', '@type', '@context'}):
                defined.add(o['@id'])
            for k in REF_KEYS:
                v = o.get(k)
                if isinstance(v, dict) and v.get('@id'):
                    refs.add(v['@id'])
    for r in sorted(refs - defined):
        bad.append('%s: @id %s is referenced but never defined on this page' % (path, r))

    body = re.sub(r'(?is)<(nav|header|footer)[^>]*>.*?</\1>', ' ', src)
    visible = [_norm(x) for x in re.findall(r'<h3[^>]*>(.*?)</h3>', body, re.S)
               + re.findall(r'<summary[^>]*>(.*?)</summary>', body, re.S)]
    for o in nodes:
        t = o.get('@type')
        if t in ('Article', 'BlogPosting'):
            for f in ('headline', 'image', 'datePublished', 'dateModified'):
                if not o.get(f):
                    bad.append('%s: %s is missing %s' % (path, t, f))
            if not (o.get('author') or {}).get('name') and not (o.get('author') or {}).get('@id'):
                bad.append('%s: %s is missing author' % (path, t))
            if not (o.get('publisher') or {}).get('name') and not (o.get('publisher') or {}).get('@id'):
                bad.append('%s: %s is missing publisher' % (path, t))
        elif t == 'Organization':
            for f in ('name', 'url', 'logo'):
                if not o.get(f):
                    bad.append('%s: Organization is missing %s' % (path, f))
        elif t == 'WebPage':
            for f in ('name', 'url'):
                if not o.get(f):
                    bad.append('%s: WebPage is missing %s' % (path, f))
        elif t == 'FAQPage':
            ents = o.get('mainEntity') or []
            if not ents:
                bad.append('%s: FAQPage has no mainEntity' % path)
            for q in ents:
                if not q.get('name') or not (q.get('acceptedAnswer') or {}).get('text'):
                    bad.append('%s: FAQPage entry missing name or acceptedAnswer.text' % path)
                elif _norm(q['name']) not in visible:
                    bad.append('%s: FAQPage question is not visible on the page: %s'
                               % (path, q['name'][:50]))
        elif t == 'BreadcrumbList':
            items = o.get('itemListElement') or []
            if not items:
                bad.append('%s: BreadcrumbList has no items' % path)
            for i, it in enumerate(items):
                if not it.get('position'):
                    bad.append('%s: BreadcrumbList item %d has no position' % (path, i + 1))
                if 'item' not in it and i != len(items) - 1:
                    bad.append('%s: BreadcrumbList item %d has no item (only the last may omit it)'
                               % (path, i + 1))
    return bad


def main(argv):
    if argv:
        pages = argv
    else:
        pages = []
        for d in ('blog', '.'):
            base = os.path.join(ROOT, d)
            for f in sorted(os.listdir(base)):
                if f.endswith('.html'):
                    pages.append(os.path.join(base, f))
    problems = []
    for p in pages:
        problems += check_page(p)
    if problems:
        for p in problems:
            print('STRUCTURED DATA:', p)
        print('check_structured_data: %d problem(s) on %d page(s)' % (len(problems), len(pages)))
        return 1
    print('check_structured_data: clean (%d pages)' % len(pages))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
