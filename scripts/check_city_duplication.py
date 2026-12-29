#!/usr/bin/env python3
"""How much of a city page is the same text as another city page - and is that text content?

Measured on 28 Dec 2026 the 73 city pages shared 18.1% of their sentences of 40 characters
or more, and the worst pair (abu-arish/bish) shared 33.3%. Two files that match prayer-times-*
are not city pages and are left out of the count by name: prayer-times-saudi-arabia.html (the
country page) and prayer-times-monthly-pdf.html (the PDF landing page). Neither is a place, so
comparing them to a city measures nothing. Almost all of it was not city content:
the calendar-subscription instructions, the "other cities" navigation and the article links
sit on every city page by design, and two neighbouring cities genuinely share their Ramadan
numbers. Counting those as duplication is a measurement that reports a problem it did not find.

So the blocks that every page carries are declared here by name. A sentence is chrome when it
matches one of them. Anything repeated across most pages that matches no declared block fails
the check and is named - otherwise the list would silently rot and the number would quietly
mean something else.

Run: python3 scripts/check_city_duplication.py [--root .] [--pairs 25]
"""
import argparse
import glob
import itertools
import os
import re
import sys

# Site-wide blocks, declared. Each is a phrase that only appears in that block.
CHROME = {
    'calendar-subscribe-ios': ('آيفون', 'سفاري'),
    'calendar-subscribe-android': ('أندرويد', 'تقويم جوجل'),
    'seasonal-note': ('تتغير أوقات الصلاة بضع دقائق',),
    'maghrib-angle': ('درجة تحت الأفق',),
    'other-cities-nav': ('أوقات الصلاة في مدن أخرى',),
    'qibla-articles': ('اتجاه القبلة من المدن السعودية',),
    'travel-prayer': ('الصلاة في السفر والعمل',),
    'times-provenance': ('المراجعة النهائية ومسؤولية النشر',),
    'times-method-link': ('الأوقات محسوبة بطريقة أم القرى من إحداثيات المدينة نفسها',),
    'year-table-note': ('كل قيمة فيه محسوبة من إحداثيات المدينة نفسها',),
}
# A sentence repeated on this share of pages and matching no declared block is an undeclared
# site-wide block, and the check fails on it.
WIDESPREAD = 0.8


def sentences(path):
    html = open(path, encoding='utf-8').read()
    html = re.sub(r'<script.*?</script>|<style.*?</style>', ' ', html, flags=re.S)
    m = re.search(r'<main[^>]*>(.*?)</main>', html, re.S)
    body = m.group(1) if m else html
    text = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', body))
    return [s.strip() for s in re.split(r'[.!؟?\n]+', text) if len(s.strip()) >= 40]


def is_chrome(s):
    return any(all(w in s for w in words) for words in CHROME.values())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default='.')
    ap.add_argument('--pairs', type=float, default=25.0)
    a = ap.parse_args()
    root = os.path.abspath(a.root)
    files = sorted(glob.glob(os.path.join(root, 'prayer-times-*.html')))
    pages = {os.path.basename(f)[len('prayer-times-'):-len('.html')]: sentences(f) for f in files}
    pages = {k: v for k, v in pages.items() if k not in ('saudi-arabia', 'monthly-pdf')}
    if not pages:
        print('FAIL: no city pages found')
        return 1

    # an undeclared block that most pages carry
    counts = {}
    for sents in pages.values():
        for s in set(sents):
            counts[s] = counts.get(s, 0) + 1
    widespread = {s: n for s, n in counts.items() if n >= WIDESPREAD * len(pages)}
    undeclared = {s: n for s, n in widespread.items() if not is_chrome(s)}
    if undeclared:
        print('FAIL: %d sentence(s) sit on %d+ of %d pages and match no declared block'
              % (len(undeclared), int(WIDESPREAD * len(pages)), len(pages)))
        for s, n in list(undeclared.items())[:5]:
            print('  x%d %s' % (n, s[:100]))
        print('Add it to CHROME with a name, or the similarity number is measuring the template.')
        return 1

    content = {k: set(s for s in v if not is_chrome(s)) for k, v in pages.items()}
    words = {k: len(' '.join(content[k]).split()) for k in content}
    rows = []
    for x, y in itertools.combinations(sorted(content), 2):
        A, B = content[x], content[y]
        if not A or not B:
            continue
        rows.append((len(A & B) / min(len(A), len(B)), len(A & B), x, y))
    rows.sort(reverse=True)

    total = sum(len(v) for v in content.values())
    distinct = len(set().union(*content.values()))
    print('city pages: %d · sentences of 40+ chars after removing %d declared site blocks: %d'
          % (len(pages), len(CHROME), total))
    print('duplicated copies: %d (%.1f%%)' % (total - distinct, 100 * (total - distinct) / total))
    print('unique words per page: min %d · average %d · max %d'
          % (min(words.values()), sum(words.values()) // len(words), max(words.values())))
    print('worst pairs:')
    for share, n, x, y in rows[:6]:
        print('  %-14s/%-14s %5.1f%% (%d shared)' % (x, y, 100 * share, n))
    over = [r for r in rows if 100 * r[0] > a.pairs]
    if over:
        print('FAIL: %d pair(s) above %.0f%% of their own content' % (len(over), a.pairs))
        for share, n, x, y in over[:5]:
            print('  %s/%s %.1f%%' % (x, y, 100 * share))
        return 1
    print('city duplication ok: no pair above %.0f%% of its own content' % a.pairs)
    return 0


if __name__ == '__main__':
    sys.exit(main())
