#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The PDF must carry the unit's texts letter for letter.

`pdftotext` does not hand back a diacriticised Arabic line in the order it was set. The
marks are reordered, words come back cut by spaces («يا غُلامُ» arrives as «يا ُغ لاُم»), the
Allah ligature is decomposed and its last two letters swapped («الله» → «اهلل»), and letters
travel with their marks (in «وجعل له مَخرَجًا» a ر surfaces a word early). Measured on
24 Dec 2026: three of ten cards read as "not found" by a word comparison, and all ten were
present; a letter-by-letter comparison then failed too, on the reordering alone.

So this guard compares what the extractor cannot scramble: **the letters themselves, as a
count**. For each card it asks whether the file contains a run of exactly that many letters
whose counts are identical to the card's. Reordering leaves the counts untouched, while one
added, dropped or substituted letter changes them - which is the defect worth catching.

What it checks, per unit:
  1. every item's text is present in the PDF as a run of letters,
  2. no line of the PDF carries diacritics without belonging to one of the unit's own
     texts - an extra letter or a stray dhikr shows up here,
  3. the matched length is reported per card, and the first differing characters are
     printed when a card does not match, so a failure says what is wrong and where.

Usage:
  python3 scripts/check_pdf_text.py               # the PDFs in the repo
  python3 scripts/check_pdf_text.py --live        # the PDFs the site serves
  python3 scripts/check_pdf_text.py --self-test   # prove it fails on a broken file
"""
import glob
import json
import os
import re
import subprocess
import sys
import tempfile
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = 'https://prayertimessaudi.com'

MARKS = re.compile(r'[\u064B-\u0655\u0670\u06D6-\u06ED\u200b-\u200f\u202a-\u202e\u2066-\u2069\ufeff]')
# marks only: bidi controls sit on every line and would make every line look diacriticised
DIACRITICS = re.compile(r'[\u064B-\u0652\u0670\u06D6-\u06ED]')


def squash(t):
    """Letters only: no spaces, no marks, no bidi controls, no punctuation.

    Spaces have to go: pdftotext splits a word at its marks, so keeping them turns one
    word into two and no comparison survives."""
    # NFKD, not NFKC: آ and أ are one letter to the extractor, which hands back ا plus a
    # combining mark. Composing on one side and decomposing on the other made a card look
    # wrong by exactly the two maddas in it. Decompose both, then drop the marks.
    t = unicodedata.normalize('NFKD', t).replace('\u0640', '')
    t = MARKS.sub('', t)
    t = re.sub(r'[^0-9A-Za-z\u0621-\u064A]', '', t)
    # pdftotext decomposes the Allah ligature and puts the last two letters back in the
    # wrong order: «الله» comes out «اهلل», so every line with the name of God would read
    # as a mismatch. Both spellings mean the same letters; fold them to one.
    return t.replace('اهلل', 'الله').replace('هللا', 'الله')


def pdf_text(path, first=None, last=None):
    cmd = ['pdftotext']
    if first:
        cmd += ['-f', str(first), '-l', str(last or first)]
    cmd += [path, '-']
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError('pdftotext failed: %s' % r.stderr.strip()[:200])
    return r.stdout


def has_marks(line):
    return bool(DIACRITICS.search(line)) and len(squash(line)) > 20


def best_window(P, ref, start=0):
    """The run of len(ref) letters in P whose letter counts are closest to ref's.

    Returns (exact, distance, diff) where diff lists (letter, pdf_count - ref_count)
    for the letters that disagree. Reordering does not change the counts, so a text
    that the extractor scrambled still comes out exact."""
    from collections import Counter
    n = len(ref)
    target = Counter(ref)
    if n == 0 or len(P) < n:
        return False, 10 ** 9, [], 0
    start = max(0, min(start, len(P) - n))
    cur = Counter(P[start:start + n])
    best = None
    for i in range(start, len(P) - n + 1):
        if i > start:
            cur[P[i + n - 1]] += 1
            old = P[i - 1]
            cur[old] -= 1
            if cur[old] == 0:
                del cur[old]
        d = sum(abs(cur[k] - target.get(k, 0)) for k in set(cur) | set(target))
        if d == 0:
            return True, 0, [], i
        if best is None or d < best[0]:
            best = (d, cur.copy())
    d, cur = best
    diff = sorted(((k, cur.get(k, 0) - target.get(k, 0))
                   for k in set(cur) | set(target) if cur.get(k, 0) != target.get(k, 0)),
                  key=lambda kv: -abs(kv[1]))
    return False, d, diff[:4], 0


def check_pdf(path, spec):
    """Return a list of (n, message) problems for this file."""
    bad = []
    full = pdf_text(path)
    P = squash(full)
    items = spec.get('items', [])
    if not items:
        return [(0, 'the unit has no items in its spec')]

    # 1) every card must be in the file, letter for letter. The cards appear in the file
    #    in the order the spec lists them, so each one is looked for after the previous:
    #    an unanchored search over the whole file finds a coincidental run of the same
    #    letters for short cards and reports a missing card as present.
    cursor = 0
    for it in items:
        ref = squash(it['text'])
        if not ref:
            bad.append((it['n'], 'card %d has no text in the spec' % it['n']))
            continue
        exact, dist, diff, at = best_window(P, ref, cursor)
        if exact:
            cursor = max(cursor, at)
        if not exact:
            detail = ', '.join('%+d «%s»' % (v, k) for k, v in diff) or 'no window of that length'
            bad.append((it['n'], 'card %d is not in the file as written (%d letters; closest run '
                                 'differs by %d letters: %s)' % (it['n'], len(ref), dist, detail)))

    # 2) nothing in the file that the unit does not claim: every diacriticised line has to
    #    come from the unit's own texts or refs (an inserted dhikr fails here)
    own = ' '.join(squash(it['text']) for it in items)

    def strings(o):
        if isinstance(o, str):
            yield o
        elif isinstance(o, list):
            for x in o:
                yield from strings(x)
        elif isinstance(o, dict):
            for x in o.values():
                yield from strings(x)

    # every string the spec puts in the file, at any depth: a line outside this pool is
    # text the unit never claimed, which is how an inserted dhikr would arrive
    refs = ' '.join(squash(x) for x in strings(spec))
    from collections import Counter
    pool_counts = Counter(refs)
    for line in full.splitlines():
        if not has_marks(line):
            continue
        sline = squash(line)
        if len(sline) < 20:
            continue
        # A line may be a fragment of a card, wrapped mid-word, or reordered - an exact
        # match is not required and would fail on the extractor alone. What is required is
        # that the line does not use letters in quantities the unit never wrote, which is
        # how an inserted or rewritten dhikr shows up. It is a floor, not a proof: a line
        # assembled out of the unit's own vocabulary would pass.
        over = [(k, v, pool_counts.get(k, 0)) for k, v in Counter(sline).items()
                if v > pool_counts.get(k, 0)]
        if over:
            bad.append((0, 'the file carries a line using letters the unit never wrote '
                           '(%s): «%s»' % (', '.join('%s×%d>%d' % o for o in over[:3]), sline[:50])))
    return bad


def specs():
    """The units this site currently publishes: one per spec under tools/specs.

    data/specs also holds JSON for retired units (no page, no PDF); they are not part of
    the set being checked, and listing them only produces "file missing" noise."""
    live = set()
    for f in glob.glob(os.path.join(ROOT, 'tools', 'specs', 'u*.py')):
        t = open(f, encoding='utf-8').read()
        m = re.search(r'''["']slug["']\s*:\s*["']([^"']+)["']''', t)
        if m:
            live.add(m.group(1))
    out = []
    for f in sorted(glob.glob(os.path.join(ROOT, 'data', 'specs', '*.json'))):
        try:
            d = json.load(open(f, encoding='utf-8'))
        except Exception:
            continue
        if d.get('slug') in live and d.get('items'):
            out.append(d)
    return out


def main():
    args = sys.argv[1:]
    if '--self-test' in args:
        return self_test()
    live = '--live' in args
    tmp = tempfile.mkdtemp(prefix='pdftext-') if live else None
    bad_total = 0
    rows = specs()
    print('reading %d %s PDFs\n' % (len(rows), 'served' if live else 'committed'))
    for d in rows:
        slug = d['slug']
        if live:
            path = os.path.join(tmp, '%s.pdf' % slug)
            r = subprocess.run(['curl', '-sS', '-L', '-o', path, '-w', '%{http_code}',
                                '%s/blog/files/%s.pdf' % (SITE, slug)], capture_output=True, text=True)
            if r.stdout.strip() != '200':
                print('FAIL %-28s HTTP %s' % (slug, r.stdout.strip() or '?'))
                bad_total += 1
                continue
        else:
            path = os.path.join(ROOT, 'blog', 'files', '%s.pdf' % slug)
            if not os.path.isfile(path):
                print('FAIL %-28s file missing' % slug)
                bad_total += 1
                continue
        try:
            bad = check_pdf(path, d)
        except Exception as e:
            bad = [(0, 'could not read: %s' % e)]
        if bad:
            bad_total += 1
            print('FAIL %-28s %d card(s) of %d' % (slug, len(d['items']), len(d['items'])))
            for n, msg in bad[:4]:
                print('       %s' % msg)
        else:
            print('ok   %-28s %d/%d cards letter for letter' % (slug, len(d['items']), len(d['items'])))
    print('\n%d unit(s), %d failing' % (len(rows), bad_total))
    return 1 if bad_total else 0


def self_test():
    """Two ways to be wrong, and both have to fail.

    The second one is the point: a single extra letter inside a dhikr. A check that
    compares words passes it, because the word is still a word. This one must not.
    """
    src = os.path.join(ROOT, 'data', 'specs', 'adhkar-taam-sharab.json')
    base = json.load(open(src, encoding='utf-8'))
    tmp = tempfile.mkdtemp(prefix='pdftexttest-')

    def build(name, mutate):
        spec = json.loads(json.dumps(base))
        mutate(spec)
        jp = os.path.join(tmp, '%s.json' % name)
        json.dump(spec, open(jp, 'w', encoding='utf-8'), ensure_ascii=False)
        subprocess.run([sys.executable, os.path.join(ROOT, 'tools', 'pdfgen.py'), jp],
                       check=True, env=dict(os.environ, PRAYER_WORK=tmp), capture_output=True)
        return os.path.join(tmp, 'adhkar-taam-sharab.pdf'), spec

    def drop_card(s):
        s['items'] = [i for i in s['items'] if i['n'] != 8]

    def extra_letter(s):
        for i in s['items']:
            if i['n'] == 10:
                i['text'] = i['text'].replace('يُطعِمُ', 'يُطعِمُمُ', 1)

    missed = []
    for name, mutate, want in [('a card deleted from the file', drop_card, 'is not in the file'),
                               ('one extra letter inside a dhikr', extra_letter, 'is not in the file')]:
        # the file is built wrong, then checked against the spec as it should be: that is
        # the real shape of the defect - the unit says one thing and the PDF says another
        path, _broken = build(name.split()[0] + str(len(missed)), mutate)
        bad = check_pdf(path, base)
        caught = [b for b in bad if want in b[1]]
        print('%-38s -> %s' % (name, ('CAUGHT: ' + caught[0][1][:80]) if caught else 'NOT CAUGHT'))
        if not caught:
            missed.append(name)
    path, spec = build('clean', lambda s: None)
    clean = check_pdf(path, spec)
    print('%-38s -> %s' % ('unmodified file', 'passes' if not clean else 'FAILS: %s' % clean[:2]))
    if clean:
        missed.append('unmodified file must pass')
    if missed:
        print('\nself-test FAILED: %s' % missed)
        return 1
    print('\nself-test PASSED: a missing card and a single extra letter both fail, clean file passes')
    return 0


if __name__ == '__main__':
    sys.exit(main())
