#!/usr/bin/env python3
"""Fail when a page compares something with itself.

A differences table states how far each city sits from a reference city. The reference
city's own row is not a difference, and printing it as 0/0/0 is the same mistake as the
Riyadh imsakiyya page that reported "الفرق عن الرياض في أول يوم: 0 دقيقة" - a slot where a
difference belongs, filled with a number that says nothing. It stayed on the site for
weeks because nothing looked for it: 13 region pages carried one each, plus the Riyadh
page (24 Dec 2026).

The rule: in any table whose caption says "الفرق"/"الفروق", no row may be all zeros, and
the reference city named in the caption may not appear as a row unless it is marked
"(المرجع)".

Run: python3 scripts/check_zero_diffs.py [--root DIR]
"""
import argparse
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CELL = re.compile(r'<td[^>]*>([^<]*)</td>')
ZERO = re.compile(r'^(0|٠|\+0|-0|−0)$')
# "0 دقيقة" in a row whose label says "الفرق" is the same mistake in a key/value table:
# the Riyadh imsakiyya page carried "الفرق عن الرياض في أول يوم: 0 دقيقة" for weeks
ZERO_DURATION = re.compile(r'^(0|٠|\+0|-0|−0)\s*(دقيقة|دقائق|دقايق|دقيقتين|ساعة|ساعات)?$')
DIFF_LABEL = re.compile(r'(الفرق|^فرق)')


def tables(html):
    for m in re.finditer(r'<table>(.*?)</table>', html, re.S):
        yield m.group(1)


def rows(tbl):
    """(label, cells) per row. The label is a <th> when the row has one, and the first
    <td> otherwise: the imsakiyya numbers tables are key/value rows with no <th>."""
    for m in re.finditer(r'<tr>(.*?)</tr>', tbl, re.S):
        body = m.group(1)
        head = re.search(r'<th[^>]*>(.*?)</th>', body, re.S)
        cells = CELL.findall(body)
        if head is not None:
            label, values = head.group(1), cells
        else:
            label, values = (cells[0], cells[1:]) if len(cells) >= 2 else ('', [])
        if not label or not values:
            continue
        yield re.sub(r'<[^>]+>', '', label).strip(), [c.strip() for c in values]


def check_file(path):
    html = open(path, encoding='utf-8').read()
    html = re.sub(r'(?is)<script.*?</script>', ' ', html)
    bad = []
    for tbl in tables(html):
        cap = re.search(r'<caption>(.*?)</caption>', tbl, re.S)
        caption = re.sub(r'<[^>]+>', '', cap.group(1)) if cap else ''
        is_diff = 'الفرق' in caption
        ref = re.search(r'عن (.+?) في', caption) if is_diff else None
        ref = ref.group(1).strip() if ref else None
        for name, cells in rows(tbl):
            if not cells:
                continue
            # any table: a row labelled as a difference may not state zero
            if DIFF_LABEL.search(name) and all(ZERO_DURATION.match(c) for c in cells):
                bad.append('%s: row "%s" states a zero difference - either the page is comparing '
                           'a thing with itself, or the two are genuinely equal and the sentence '
                           'should say so' % (path, name))
            if not is_diff:
                continue
            if all(ZERO.match(c) for c in cells):
                bad.append('%s: row "%s" in a differences table is all zeros - the page is '
                           'comparing it with itself' % (path, name))
            if ref and name == ref:
                bad.append('%s: the reference city "%s" is listed as a difference row; mark it '
                           '"(المرجع)" or leave it out' % (path, name))
    return bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default=HERE)
    a = ap.parse_args()
    pages = 0
    bad = []
    for dirpath, dirnames, filenames in os.walk(a.root):
        dirnames[:] = [d for d in dirnames if d not in ('.git', 'node_modules', 'downloads', 'assets')]
        for fn in sorted(filenames):
            if not fn.endswith('.html'):
                continue
            p = os.path.join(dirpath, fn)
            pages += 1
            bad += check_file(p)
    for b in bad:
        print('FAIL:', os.path.relpath(b.split(':')[0], a.root) + ':' + b.split(':', 1)[1])
    print('zero-difference check: %d problem(s) on %d page(s)' % (len(bad), pages))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
