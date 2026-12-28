#!/usr/bin/env python3
"""A citation names its source; it does not date it.

Every spec used to end its first source with «تاريخ النشر: {date}», so a fatwa page printed
the article's own publish date inside the citation and the fatwa looked as if it had been
published that day. Found on six pages on 27 Dec 2026, fixed in the pages, and back on nine
pages on 28 Dec 2026 because the fix was in the pages and the {date} lived in the spec: the
builder put it back on the next rebuild.

The fix is in tools/unit.py (SRC_DATE, applied to every source item). This holds it: a list
item that carries a link and then a publication date is the defect, whatever wrote it. The
page's own date-line above the article is a different thing and is not touched here.

    python3 scripts/check_source_dates.py [files...]
"""
import glob
import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# «…</a>. تاريخ النشر: 28 ديسمبر 2026» inside one list item
BAD = re.compile(r'<li>[^\n]*<a\s[^>]*>[^\n]*?</a>[^\n]{0,40}تاريخ النشر\s*:?\s*\d{1,2}\s+\S+\s+\d{4}')


def main(argv):
    files = argv or sorted(glob.glob(os.path.join(REPO, '*.html'))
                           + glob.glob(os.path.join(REPO, 'blog', '*.html')))
    bad = []
    for path in files:
        html = open(path, encoding='utf-8').read()
        for m in BAD.finditer(html):
            line = html.count('\n', 0, m.start()) + 1
            bad.append((os.path.relpath(path, REPO), line, m.group(0)[:110]))
    if bad:
        print('FAIL: %d citation(s) carry the page\'s own publication date' % len(bad))
        for path, line, text in bad[:5]:
            print('  %s:%d %s' % (path, line, text))
        print('The source list names the source; the date stands in the article header.')
        return 1
    print('source dates ok: %d page(s), no citation carries a publication date' % len(files))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
