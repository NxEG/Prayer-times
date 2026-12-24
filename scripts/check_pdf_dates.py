#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The guard that reads the PDF, not the spec that produced it.

Every date guard on this site until now measured the *inputs*: the spec file said
`date_published`, the builder said it filled `cover_meta`, and both were true while
24 of 28 live PDFs still printed «تاريخ الأخذ» and eight printed a cover date their
own page contradicted. A guard that measures inputs cannot see that. This one opens
the file a reader downloads, extracts its text, and reads the two dates off the page.

For every unit it requires, in the served PDF:
  1. the phrase «تاريخ الأخذ» appears nowhere (the label is «تاريخ النشر»),
  2. no `{token}` is left in the text (an unfilled `{date}` shipped three times),
  3. the cover carries a date, and it equals the spec's `date_published`,
  4. `date_published` equals the day the page URL was first committed, and
  5. every «تاريخ النشر» line inside the file agrees with the cover: a cover that
     contradicts its own page is a FAIL, not a style note.

On a shallow clone (`--depth N`) nearly every unit fails: "the first commit that added
this URL" is then just the oldest commit the clone has, so the publish date looks wrong
everywhere. That failure is correct - the guard will not pass on history it cannot see -
but the result means nothing until the clone has full history (`git fetch --unshallow`).

Usage:
  python3 scripts/check_pdf_dates.py            # the files in the repo
  python3 scripts/check_pdf_dates.py --live     # the files the site serves
  python3 scripts/check_pdf_dates.py --self-test  # prove it fails on a bad file
"""
import glob
import os
import re
import subprocess
import sys
import tempfile
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = 'https://prayertimessaudi.com'

MONTHS = {'يناير': 1, 'فبراير': 2, 'مارس': 3, 'أبريل': 4, 'ابريل': 4, 'مايو': 5,
          'يونيو': 6, 'يوليو': 7, 'أغسطس': 8, 'اغسطس': 8, 'سبتمبر': 9,
          'أكتوبر': 10, 'اكتوبر': 10, 'نوفمبر': 11, 'ديسمبر': 12}
DIAC = re.compile(r'[\u064B-\u0652\u0670\u06D6-\u06ED]')
# bidi marks and control characters: pdftotext wraps Arabic runs in them, so
# «تاريخ النشر: 10» arrives as «تاريخ النشر‪ 10 :‬» and a naive regex misses it
CTRL = re.compile(r'[\u200b-\u200f\u202a-\u202e\u2066-\u2069\ufeff\x00-\x1f]')

OLD_LABEL = 'تاريخ الأخذ'
NEW_LABEL = 'تاريخ النشر'


def clean(t):
    return CTRL.sub('', DIAC.sub('', t))


def specs():
    """slug + date_published for every active spec, oldest unit first."""
    out = []
    files = sorted(glob.glob(os.path.join(ROOT, 'tools', 'specs', 'u*.py')),
                   key=lambda p: int(re.search(r'u(\d+)', os.path.basename(p)).group(1)))
    for f in files:
        t = open(f, encoding='utf-8').read()
        m = re.search(r'''["']slug["']\s*:\s*["']([^"']+)["']''', t)
        d = re.search(r'''["']date_published["']\s*:\s*["']([^"']+)["']''', t)
        if not m:
            continue
        out.append((os.path.basename(f), m.group(1), d.group(1) if d else None))
    return out


def first_commit(slug):
    """The day this URL was first published. No --follow: a rewritten page is the
    same URL, and its publish date is the day the URL first existed."""
    r = subprocess.run(['git', 'log', '--diff-filter=A', '--format=%ad', '--date=short',
                        '--', 'blog/%s.html' % slug],
                       cwd=ROOT, capture_output=True, text=True).stdout.strip().splitlines()
    return r[-1].strip() if r else None


def dates_near(text):
    """Every «تاريخ النشر» line, read as a date.

    The text is bidi-reordered, so the day, month and year can arrive in any order
    around the label. Take a window around it and pick out the parts by kind."""
    found = []
    for m in re.finditer(re.escape(NEW_LABEL), text):
        win = text[max(0, m.start() - 20):m.end() + 60]
        month = next((v for k, v in MONTHS.items() if k in win), None)
        years = re.findall(r'(?<!\d)(20\d{2})(?!\d)', win)
        days = [int(x) for x in re.findall(r'(?<!\d)(\d{1,2})(?!\d)', win)]
        # the digit regex cannot match inside the 4-digit year (guarded on both
        # sides), so every remaining number is a candidate day. Filtering on the
        # year's first two digits once ate a real day: 20 was dropped as "20xx".
        if month and days:
            day = days[0]
            year = int(years[0]) if years else 2026
            if 1 <= day <= 31:
                found.append('%04d-%02d-%02d' % (year, month, day))
    return found


def pdf_text(path, first=None, last=None):
    cmd = ['pdftotext']
    if first:
        cmd += ['-f', str(first), '-l', str(last or first)]
    cmd += [path, '-']
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError('pdftotext failed on %s: %s' % (path, r.stderr.strip()[:200]))
    return r.stdout


def check_pdf(path, slug, dp, first):
    """Return the list of reasons this file fails. Empty list = it passes."""
    bad = []
    cover_txt = clean(pdf_text(path, 1, 1))
    full_txt = clean(pdf_text(path))

    if OLD_LABEL in full_txt:
        bad.append('still prints «%s»' % OLD_LABEL)
    if NEW_LABEL not in cover_txt:
        bad.append('cover carries no «%s» line at all' % NEW_LABEL)
    # pdftotext renders an unfilled {date} as «}date{» in an RTL run, so a plain
    # brace-pair regex misses exactly the token this check exists for
    tok = re.findall(r'[{}][a-z_]{2,}[{}]|\{[^}]{1,20}\}', full_txt)
    if tok:
        bad.append('unfilled token %s in the text' % sorted(set(tok))[:3])

    cover_dates = dates_near(cover_txt)
    if not cover_dates:
        bad.append('cover date not readable')
        cover = None
    else:
        cover = cover_dates[0]
        if len(set(cover_dates)) > 1:
            bad.append('cover carries more than one date: %s' % sorted(set(cover_dates)))

    # the page's own source line, plus the cover's, must agree
    all_dates = sorted(set(dates_near(full_txt)))
    if len(all_dates) > 1:
        bad.append('the file contradicts itself: %s' % all_dates)

    if cover and dp and cover != dp:
        bad.append('cover says %s, date_published says %s' % (cover, dp))
    if dp and first and dp != first:
        bad.append('date_published %s is not the first commit %s' % (dp, first))
    if cover and first and cover != first:
        bad.append('cover says %s, first commit %s' % (cover, first))
    return bad


def check_page(path, slug, dp, first):
    """The page half of the same question.

    `dateModified` before `datePublished` is impossible, and a build can produce it
    (a spec carrying a stale `date_modified`). A page that changed its visible text
    today must also say so: a page that moved and does not admit it is the same
    inconsistency as a cover that disagrees with its page, pointing the other way.
    """
    bad = []
    html = open(path, encoding='utf-8').read()
    pub = re.search(r'"datePublished"\s*:\s*"([^"]+)"', html)
    mod = re.search(r'"dateModified"\s*:\s*"([^"]+)"', html)
    if not pub:
        bad.append('page has no datePublished')
    elif dp and pub.group(1)[:10] != dp:
        bad.append('page datePublished %s, spec %s' % (pub.group(1)[:10], dp))
    if not mod:
        bad.append('page has no dateModified')
    if pub and mod and mod.group(1)[:10] < pub.group(1)[:10]:
        bad.append('dateModified %s is before datePublished %s'
                   % (mod.group(1)[:10], pub.group(1)[:10]))
    if dp and mod and mod.group(1)[:10] < dp:
        bad.append('dateModified %s is before date_published %s' % (mod.group(1)[:10], dp))
    if '{date}' in html:
        bad.append('page still shows a {date} token')
    # the visible date line is what a reader sees; it must agree with the structured one
    line = re.search(r'تاريخ النشر[^0-9]{0,12}([0-9]{4}-[0-9]{2}-[0-9]{2})', html)
    if not line:
        vis = dates_near(clean(re.sub(r'<[^>]+>', ' ', html)))
        if dp and vis and vis[0] != dp:
            bad.append('visible date says %s, datePublished says %s' % (vis[0], dp))
    elif dp and line.group(1) != dp:
        bad.append('visible date says %s, datePublished says %s' % (line.group(1), dp))
    return bad


def collect(live=False, tmp=None):
    """[(slug, dp, first, path, fetch_note)] for every unit."""
    rows = []
    for _unit, slug, dp in specs():
        if live:
            path = os.path.join(tmp, '%s.pdf' % slug)
            url = '%s/blog/files/%s.pdf' % (SITE, slug)
            r = subprocess.run(['curl', '-sS', '-L', '-o', path, '-w', '%{http_code}', url],
                               capture_output=True, text=True)
            note = 'HTTP %s' % (r.stdout.strip() or '?')
            if r.returncode or r.stdout.strip() != '200':
                rows.append((slug, dp, first_commit(slug), path, note))
                continue
        else:
            path = os.path.join(ROOT, 'blog', 'files', '%s.pdf' % slug)
            note = ''
            if not os.path.isfile(path):
                rows.append((slug, dp, first_commit(slug), path, 'FILE MISSING'))
                continue
        rows.append((slug, dp, first_commit(slug), path, note))
    return rows


def report(rows):
    bad_total = 0
    for slug, dp, first, path, note in rows:
        if note.startswith('HTTP') and note != 'HTTP 200' or note in ('FILE MISSING',):
            print('FAIL %-28s %s' % (slug, note))
            bad_total += 1
            continue
        try:
            bad = check_pdf(path, slug, dp, first)
        except Exception as e:  # a file we cannot read is not a pass
            bad = ['could not read: %s' % e]
        page = os.path.join(ROOT, 'blog', '%s.html' % slug)
        if os.path.isfile(page):
            bad += check_page(page, slug, dp, first)
        else:
            bad.append('page blog/%s.html is missing' % slug)
        if bad:
            bad_total += 1
            print('FAIL %-28s %s' % (slug, '; '.join(bad)))
        else:
            print('ok   %-28s cover=page=spec=first=%s' % (slug, dp))
    print('\n%d unit(s) checked, %d failing' % (len(rows), bad_total))
    return bad_total


def self_test():
    """Build one PDF per failure mode and require each to be caught.

    A guard that has never been seen to fail is not a guard. Three files, each
    wrong in exactly one of the three ways this guard exists for, so a check that
    quietly stopped working shows up as an uncaught case rather than as a pass.
    """
    import json
    src = os.path.join(ROOT, 'data', 'specs', 'adhkar-safar.json')
    base = json.load(open(src, encoding='utf-8'))
    dp = '2026-12-17'          # adhkar-safar's real publish date
    tmp = tempfile.mkdtemp(prefix='pdfdatestest-')

    def build(name, mutate):
        spec = json.loads(json.dumps(base))
        mutate(spec)
        jp = os.path.join(tmp, '%s.json' % name)
        json.dump(spec, open(jp, 'w', encoding='utf-8'), ensure_ascii=False)
        subprocess.run([sys.executable, os.path.join(ROOT, 'tools', 'pdfgen.py'), jp],
                       check=True, env=dict(os.environ, PRAYER_WORK=tmp), capture_output=True)
        return os.path.join(tmp, 'adhkar-safar.pdf')

    def old_label(s):
        s['cover_meta'] = s['cover_meta'].replace(NEW_LABEL, OLD_LABEL)
        s['method_ul'] = [x.replace(NEW_LABEL, OLD_LABEL) for x in s['method_ul']]

    def wrong_cover_date(s):
        # the cover keeps a «تاريخ النشر» line but dates it a week before the page:
        # the file now carries two dates that disagree, which is the real defect
        s['cover_meta'] = s['cover_meta'].replace('17 ديسمبر 2026', '1 ديسمبر 2026')
        s['method_ul'] = [NEW_LABEL + ': 17 ديسمبر 2026<br>' + s['method_ul'][0]] + s['method_ul'][1:]

    def left_token(s):
        s['method_ul'] = [x + ' {date}' for x in s['method_ul']]

    cases = [('old label «تاريخ الأخذ»', old_label, 'still prints'),
             ('cover date contradicts the page', wrong_cover_date, 'contradicts itself'),
             ('unfilled {date} token left in the file', left_token, 'token')]
    missed = []
    for name, mutate, want in cases:
        path = build(name.split()[0], mutate)
        bad = check_pdf(path, 'adhkar-safar', dp, dp)
        caught = [b for b in bad if want in b]
        print('%-42s -> %s' % (name, ('CAUGHT: ' + caught[0]) if caught else 'NOT CAUGHT (%s)' % (bad or 'passed')))
        if not caught:
            missed.append(name)
    # and the unmutated file must pass, or the guard fails everything and proves nothing
    path = build('clean', lambda s: None)
    clean_bad = check_pdf(path, 'adhkar-safar', dp, dp)
    print('%-42s -> %s' % ('unmodified file', 'passes' if not clean_bad else 'FAILS: %s' % clean_bad))
    if clean_bad:
        missed.append('unmodified file must pass')
    # page side: a dateModified that precedes the publish date is impossible, and a
    # build can produce it from a spec carrying a stale date_modified
    page = os.path.join(tmp, 'backwards.html')
    open(page, 'w', encoding='utf-8').write(
        '<script type="application/ld+json">{"datePublished":"2026-12-17",'
        '"dateModified":"2026-12-01"}</script><p>تاريخ النشر: 2026-12-17</p>')
    bad = check_page(page, 'adhkar-safar', dp, dp)
    caught = [b for b in bad if 'before datePublished' in b]
    print('%-42s -> %s' % ('dateModified before datePublished', ('CAUGHT: ' + caught[0]) if caught else 'NOT CAUGHT (%s)' % (bad or 'passed')))
    if not caught:
        missed.append('dateModified before datePublished')
    if missed:
        print('\nself-test FAILED: %s' % missed)
        return 1
    print('\nself-test PASSED: every failure mode caught, clean file still passes')
    return 0


def main():
    args = sys.argv[1:]
    if '--self-test' in args:
        return self_test()
    live = '--live' in args
    tmp = tempfile.mkdtemp(prefix='pdflive-') if live else None
    rows = collect(live=live, tmp=tmp)
    print('reading %s PDFs\n' % ('the served' if live else 'the committed'))
    return 1 if report(rows) else 0


if __name__ == '__main__':
    sys.exit(main())
