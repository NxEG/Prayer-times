#!/usr/bin/env python3
"""The page must state the numbers its own file actually has.

Three times in one day a unit grew and the prose did not follow: a title said
"أربع صيغ" over six cards, a lead said "صفحتان" over a three-page PDF, an FAQ
asked about "الخامسة" of ten. The file sits next to the page, so the declared
number is cheap to compare. A disagreement fails the build.

Only the places that declare the file are checked (title, description, h1, lead,
the blog card, the download line, FAQ questions), and only the first count in
each: prose may legitimately count parts ("أربع آيات وست صيغ" inside ten).
"""
import os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIAC = re.compile(r'[\u064B-\u0652\u0670\u06D6-\u06ED]')

UNITS = {'واحدة':1,'واحد':1,'اثنتان':2,'اثنان':2,'اثنتين':2,'اثنين':2,'ثلاث':3,'ثلاثة':3,
         'أربع':4,'أربعة':4,'خمس':5,'خمسة':5,'ست':6,'ستة':6,'سبع':7,'سبعة':7,
         'ثماني':8,'ثمانية':8,'تسع':9,'تسعة':9,'عشر':10,'عشرة':10}
TEENS = {'أحد عشر':11,'إحدى عشرة':11,'اثنا عشر':12,'اثنتا عشرة':12,'ثلاثة عشر':13,'ثلاث عشرة':13,
         'أربعة عشر':14,'أربع عشرة':14,'خمسة عشر':15,'خمس عشرة':15,'ستة عشر':16,'ست عشرة':16,
         'سبعة عشر':17,'سبع عشرة':17,'ثمانية عشر':18,'ثماني عشرة':18,'تسعة عشر':19,'تسع عشرة':19,
         'عشرون':20,'عشرين':20}
# 'دعاء/أدعية' are left out on purpose: «خمس أدعية للذرية» in a six-card file is
# a description of its content, not a claim about how many cards it has.
NOUNS = ('صيغة','صيغ','جملة','جمل','بطاقة','بطاقات','نص','نصوص','فقرة','فقرات')
PAGES = {'صفحة واحدة':1,'صفحتان':2,'صفحتين':2,'ثلاث صفحات':3,'أربع صفحات':4,'خمس صفحات':5,
         'ست صفحات':6,'سبع صفحات':7,'ثماني صفحات':8,'تسع صفحات':9}

def norm(t):
    return DIAC.sub('', t)

def first_item_count(text):
    """First «N <card noun>» in the text, longest number phrase winning."""
    t = norm(text)
    nounpat = '|'.join(NOUNS)
    best = None
    for phrase, n in sorted(list(TEENS.items()) + list(UNITS.items()), key=lambda kv: -len(kv[0])):
        m = re.search(r'(?<![\u0621-\u064A])' + re.escape(norm(phrase)) + r'\s+(?:%s)' % nounpat, t)
        if m and (best is None or m.start() < best[0]):
            best = (m.start(), m.group(0), n)
    return (best[1], best[2]) if best else None

def noun_then_number(text):
    """«الصيغ الخمس» / «الأربع» style: noun first, number after."""
    t = norm(text)
    pat = r'(?:الصيغ|الجمل|البطاقات|النصوص|الفقرات)\s+ال(' + '|'.join(UNITS) + r')(?![\u0621-\u064A])'
    m = re.search(pat, t)
    if m:
        return (m.group(0), UNITS[m.group(1)])
    m = re.search(r'لماذا\s+ال(' + '|'.join(UNITS) + r')(?![\u0621-\u064A])', t)
    if m:
        return (m.group(0), UNITS[m.group(1)])
    return None

def page_counts(text):
    """Only claims about the file's own length: «الملف أربع صفحات», «بحجم A4
    وصفحتان». A sentence about where the texts sit («مرقّمة على صفحتين») or about
    the source («في الصفحتين المصدر») is not a claim about the file."""
    t = norm(text)
    out = []
    for k in PAGES:
        for m in re.finditer(re.escape(norm(k)), t):
            if t[max(0, m.start() - 1):m.start()] == 'ل':
                continue  # «الصفحتان الثانية والثالثة» names pages, it is not a total
            before = t[max(0, m.start() - 30):m.start()]
            if before.rstrip().endswith('على'):
                continue  # «مرقّمة على صفحتين»: where the texts sit, not the file's length
            if 'الملف' in before or 'A4' in before or 'بحجم' in before:
                out.append((m.group(0), PAGES[norm(k)]))
    return out

def card_desc_of(slug):
    path = os.path.join(ROOT, 'blog.html')
    if not os.path.exists(path):
        return ''
    h = open(path, encoding='utf-8').read()
    m = re.search(r'href="/blog/%s\.html".*?</a>' % re.escape(slug), h, re.S)
    if not m:
        return ''
    p = re.search(r'<p>(.*?)</p>', m.group(0), re.S)
    return re.sub(r'<[^>]+>', ' ', p.group(1)) if p else ''

def check(page):
    path = os.path.join(ROOT, page)
    if not os.path.exists(path):
        return []
    html = open(path, encoding='utf-8').read()
    slug = os.path.basename(page)[:-5]
    cards = len(re.findall(r'<li><p class="dt">', html))
    if not cards:
        return []
    def grab(pat, flags=re.S):
        return [re.sub(r'<[^>]+>', ' ', m.group(1)) for m in re.finditer(pat, html, flags)]
    fields = []
    fields += [('title', x) for x in grab(r'<title>(.*?)</title>')]
    fields += [('description', x) for x in grab(r'<meta (?:name|property)="(?:description|og:description|twitter:description)" content="([^"]*)"')]
    fields += [('h1', x) for x in grab(r'<h1>(.*?)</h1>')]
    fields += [('lead', x) for x in grab(r'<p class="lead">(.*?)</p>')]
    fields += [('download line', x) for x in grab(r'<p class="dl-meta">(.*?)</p>')]
    fields += [('card', card_desc_of(slug))]
    questions = grab(r'<h3>(.*?)</h3>')
    fields += [('FAQ question', x) for x in questions]

    bad = []
    for name, text in fields:
        if not text:
            continue
        got = first_item_count(text)
        if got and got[1] != cards:
            bad.append('%s: %s says "%s" (%d) but the page renders %d cards' % (page, name, got[0], got[1], cards))
    for q in questions:
        got = noun_then_number(q)
        if got and got[1] != cards:
            bad.append('%s: FAQ question says "%s" (%d) but the page renders %d cards' % (page, got[0], got[1], cards))

    pdf = os.path.join(ROOT, 'blog', 'files', '%s.pdf' % slug)
    if os.path.exists(pdf):
        info = subprocess.run(['pdfinfo', pdf], capture_output=True, text=True).stdout
        m = re.search(r'^Pages:\s+(\d+)', info, re.M)
        pages = int(m.group(1)) if m else None
        if pages:
            visible = re.sub(r'<(script|style).*?</\1>', ' ', html, flags=re.S)
            visible = re.sub(r'<[^>]+>', ' ', visible)
            for phrase, n in page_counts(visible):
                if n != pages:
                    bad.append('%s: says "%s" (%d) but the PDF has %d pages' % (page, phrase, n, pages))
    return sorted(set(bad))

if __name__ == '__main__':
    args = sys.argv[1:]
    if args:
        pages = args
    else:
        pages = []
        for d in ('blog', '.'):
            for f in sorted(os.listdir(os.path.join(ROOT, d))):
                if f.endswith('.html'):
                    pages.append(os.path.join(d, f) if d != '.' else f)
    problems = []
    for p in pages:
        problems += check(p)
    if problems:
        for p in problems:
            print('COUNT MISMATCH:', p)
        print('check_counts: %d mismatch(es) on %d page(s)' % (len(problems), len(pages)))
        sys.exit(1)
    print('check_counts: declared numbers match the files (%d pages)' % len(pages))
