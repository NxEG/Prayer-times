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
# called with explicit pages (the push guard) means those pages must be checked;
# called with none it is a site-wide sweep and a missing spec is not a failure
STRICT = bool([a for a in sys.argv[1:] if a.endswith('.html')])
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

ORDINALS = {'الأولى':1,'الأول':1,'الثانية':2,'الثاني':2,'الثالثة':3,'الثالث':3,'الرابعة':4,'الرابع':4,
            'الخامسة':5,'الخامس':5,'السادسة':6,'السادس':6,'السابعة':7,'السابع':7,'الثامنة':8,'الثامن':8,
            'التاسعة':9,'التاسع':9,'العاشرة':10,'العاشر':10,'الحادية عشرة':11,'الثانية عشرة':12}
SHEETS = {'ورقة واحدة':1,'ورقتان':2,'ورقتين':2,'ثلاث أوراق':3,'أربع أوراق':4,'خمس أوراق':5,'ست أوراق':6}

def ordinal_claims(text, card_nouns=('الجملة','الصيغة','البطاقة','النص','الفقرة','الذكر')):
    """«الجملة الخامسة» on a ten-card page: the reader counts, so this is a claim."""
    t = norm(text)
    out = []
    for noun in card_nouns:
        for m in re.finditer(re.escape(norm(noun)) + r'\s+(' + '|'.join(ORDINALS) + r')(?![\u0621-\u064A])', t):
            out.append((m.group(0), ORDINALS[m.group(1)]))
    return out

def sheet_claims(text):
    """«ورقتان على الوجهين» is a claim about the printed sheet count."""
    t = norm(text)
    out = []
    for k, n in SHEETS.items():
        for m in re.finditer(re.escape(norm(k)), t):
            out.append((m.group(0), n))
    return out

def spec_items(slug):
    """The unit's own item list. data/specs is tracked in the repo; tools/work is
    gitignored, so it is only a fallback for a machine that just built the unit."""
    import json
    for path in (os.path.join(ROOT, 'data', 'specs', '%s.json' % slug),
                 os.path.join(ROOT, 'tools', 'work', '%s-pdf.json' % slug)):
        if os.path.exists(path):
            try:
                return json.load(open(path, encoding='utf-8')).get('items')
            except Exception:
                return None
    return None

def pdf_text(pdf, first_page=None):
    cmd = ['pdftotext'] + (['-f', str(first_page), '-l', str(first_page)] if first_page else []) + [pdf, '-']
    r = subprocess.run(cmd, capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else ''

PAGE_WORDS = {'الأولى': 1, 'الأول': 1, 'الثانية': 2, 'الثاني': 2, 'الثالثة': 3, 'الثالث': 3,
              'الرابعة': 4, 'الرابع': 4, 'الخامسة': 5, 'الخامس': 5, 'السادسة': 6, 'السادس': 6}
CONTENT = ('نص', 'دعاء', 'ذكر', 'أذكار', 'بطاق', 'صيغ', 'صيغة', 'جمل', 'الحديث')


def page_ref_defects(page_html_text, pdf_all, pdf_first, pages, page):
    """A page number inside the prose is a claim about the file's layout.

    «نص الدعاء في الصفحة الأولى» is wrong when page 1 is the cover, and «الصفحة
    الخامسة» is wrong in a three-page file. Both the page and the PDF carry such
    sentences, so both are scanned.
    """
    out = []
    looks_cover = 'prayertimessaudi.com' in pdf_first and 'تاريخ الأخذ' in norm(pdf_first)
    for where, text in (('page', page_html_text), ('PDF', pdf_all)):
        t = norm(text)
        for m in re.finditer(r'الصفحة\s+(ال[\u0621-\u064A]+)', t):
            n = PAGE_WORDS.get(m.group(1))
            if not n:
                continue
            if n > pages:
                out.append('%s: %s says "%s" but the PDF has %d pages' % (page, where, m.group(0), pages))
                continue
            if n == 1 and looks_cover:
                near = t[max(0, m.start() - 50):m.end() + 70]
                if 'غلاف' in near:
                    continue
                if any(w in near for w in CONTENT):
                    out.append('%s: %s says "%s" about the text, but page 1 of the PDF is the cover'
                               % (page, where, m.group(0)))
    return out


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
            after = t[m.end():m.end() + 25]
            if 'وجهين' in after or 'الوجهين' in after or before.rstrip().endswith('فيكون'):
                continue  # «ويُطبع على وجهين فيكون صفحتين»: sheets, not pages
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
    items = spec_items(slug)
    # a unit page is one that offers a download AND carries an items list; a
    # download page with no list at all (a tracker) has nothing to count
    is_unit = 'dl-btn' in html and ('<ol class="adhk"' in html or 'class="rf"' in html)
    # The cards are counted from the page's own structure, inside <main>, never from
    # the spec and never from a class name. Scoped to <main> so a breadcrumb <ol>
    # cannot stand in for the card list, and a unit with no card list at all fails
    # loudly instead of falling back to whatever list happens to be there.
    main_html = re.search(r'<main[\s>].*?</main>', html, re.S)
    scope = main_html.group(0) if main_html else html
    rendered = 0
    fallback = 0
    for block in re.findall(r'<ol[^>]*>(.*?)</ol>', scope, re.S):
        n = len(re.findall(r'<li[\s>]', block))
        fallback = max(fallback, n)
        if 'class="rf"' in block or 'class="dt"' in block:
            rendered = max(rendered, n)
    if is_unit and not rendered:
        return ['%s: card template not found — no <ol> inside <main> whose items carry '
                'class="rf" or class="dt" (largest <ol> has %d <li>)' % (page, fallback)]
    if not rendered:
        rendered = fallback
    cards = rendered
    if items and rendered and len(items) != rendered:
        bad_cards = ['%s: the spec has %d items but the page renders %d cards'
                     % (page, len(items), rendered)]
    else:
        bad_cards = []

    def grab(pat, flags=re.S):
        return [re.sub(r'<[^>]+>', ' ', m.group(1)) for m in re.finditer(pat, html, flags)]
    fields = []
    fields += [('title', x) for x in grab(r'<title>(.*?)</title>')]
    fields += [('og:title', x) for x in grab(r'<meta property="og:title" content="([^"]*)"')]
    fields += [('twitter:title', x) for x in grab(r'<meta name="twitter:title" content="([^"]*)"')]
    fields += [('description', x) for x in grab(r'<meta (?:name|property)="(?:description|og:description|twitter:description)" content="([^"]*)"')]
    fields += [('h1', x) for x in grab(r'<h1>(.*?)</h1>')]
    fields += [('lead', x) for x in grab(r'<p class="lead">(.*?)</p>')]
    fields += [('download line', x) for x in grab(r'<p class="dl-meta">(.*?)</p>')]
    fields += [('card', card_desc_of(slug))]
    questions = grab(r'<h3>(.*?)</h3>')
    fields += [('FAQ question', x) for x in questions]
    # every paragraph, not only the headline fields: «ثم أربع جمل مرقّمة» sat in an
    # ordinary <p> on a six-card page and the field list walked straight past it
    def total_claim(x):
        """A paragraph only declares the file's count when it says so about the
        file. «لماذا أربع جمل من خمس؟» and «أقصر ثلاث جمل فيه» describe a selection,
        not a total, and must not fail the build."""
        if any(w in x for w in ('لماذا', 'أقصر', 'من خمس', 'من أصل', 'اختيار', 'تركنا', 'المصدر', 'الصفحة المصدر')):
            return False
        return any(w in x for w in ('الملف', 'الورقة تجمع', 'الورقة تحمل', 'مرقّمة', 'في بطاقات'))
    fields += [('paragraph', x) for x in grab(r'<p[^>]*>(.*?)</p>') if total_claim(x)]
    fields += [('list item', x) for x in grab(r'<li[^>]*>(.*?)</li>') if total_claim(x)]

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

    visible_all = re.sub(r'<(script|style).*?</\1>', ' ', html, flags=re.S)
    visible_all = re.sub(r'<[^>]+>', ' ', visible_all)
    def letters(t):
        return re.sub(r'[^\u0621-\u064A]', '', norm(t))
    for phrase, n in ordinal_claims(visible_all):
        if not cards:
            continue  # a page with no cards is not a unit; ordinals there are prose
        if n > cards:
            bad.append('%s: says "%s" (%d) but the page renders only %d cards' % (page, phrase, n, cards))
            continue
        # «وهو الجملة الخامسة: «اللهم أنت ربي…»»: the quote has to be card n, not
        # just a number that happens to be small enough
        if not items or n < 1 or n > len(items):
            continue
        idx = visible_all.find(phrase)
        quoted = re.search(r'[«"]([^»"]{6,80})[»"]', visible_all[idx:idx + 220]) if idx >= 0 else None
        if quoted:
            want = letters(items[n - 1]['text'])[:10]
            got = letters(quoted.group(1))[:10]
            if want and got and want != got:
                bad.append('%s: says "%s" but quotes a text that is not card %d (card %d starts "%s")'
                           % (page, phrase, n, n, items[n - 1]['text'][:40]))

    # the download button names the real file; a page whose file is not <slug>.pdf
    # used to be skipped by every PDF check without a word
    m_href = re.search(r'class="dl-btn"[^>]*href="([^"]+\.pdf)"', html) or re.search(r'href="([^"]+\.pdf)"[^>]*class="dl-btn"', html)
    pdf = None
    if m_href:
        pdf = os.path.join(ROOT, m_href.group(1).lstrip('/'))
    if not pdf or not os.path.exists(pdf):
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
            want_ds = (pages + 1) // 2
            nv = norm(visible)
            for phrase, n in sheet_claims(visible):
                for m in re.finditer(re.escape(norm(phrase)), nv):
                    after = nv[m.end():m.end() + 40]
                    if 'الوجهين' in after and n != want_ds:
                        bad.append('%s: says "%s" (%d sheets on both sides) but %d pages need %d'
                                   % (page, phrase, n, pages, want_ds))
            # the cards that actually made it into the file, and the spec's own count
            # the spec-vs-rendered comparison is done once, above
            body_txt = pdf_text(pdf)

            bad.extend(page_ref_defects(visible, body_txt, pdf_text(pdf, first_page=1), pages, page))
            if re.search(r'[{}]', body_txt):
                bad.append('%s: the PDF text still contains a {token} (fill did not reach the file)' % page)
            # NOTE: the cards inside the PDF cannot be counted from its text layer:
            # pdftotext reorders the diacritics into separate tokens. What is checked
            # is the spec's own item count against the rendered cards, plus the page
            # count of the file itself.
    return sorted(set(bad + bad_cards))

def check_faq(path):
    """FAQPage structured data must have its questions visible on the page.

    Google requires the questions to be present on the page; markup alone is a
    guideline violation. The visible question may be an <h3> (blog/units) or a
    <summary> inside <details> (city and imsakiya pages), so both count.
    """
    import json
    src = open(os.path.join(ROOT, path), encoding='utf-8').read()
    if '"FAQPage"' not in src:
        return []
    qs = []
    for block in re.findall(r'(?s)<script type="application/ld\+json">(.*?)</script>', src):
        try:
            d = json.loads(block)
        except Exception:
            continue
        if isinstance(d, dict) and d.get('@type') == 'FAQPage':
            for q in d.get('mainEntity', []):
                if q.get('name'):
                    qs.append(q['name'])
    if not qs:
        return []
    body = re.sub(r'(?is)<(nav|header|footer)[^>]*>.*?</\1>', ' ', src)
    visible = re.findall(r'<h3[^>]*>(.*?)</h3>', body, re.S) + re.findall(r'<summary[^>]*>(.*?)</summary>', body, re.S)
    def norm2(t):
        t = re.sub(r'<[^>]+>', ' ', t)
        t = norm(t)
        return re.sub(r'\s+', ' ', t).strip()
    vis = [norm2(v) for v in visible]
    missing = [q for q in qs if norm2(q) not in vis]
    if missing:
        return ['%s: FAQPage has %d question(s) in JSON-LD, %d not visible on the page (first: %s)'
                % (path, len(qs), len(missing), missing[0][:60])]
    return []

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
        problems += check_faq(p)
    if problems:
        for p in problems:
            print('COUNT MISMATCH:', p)
        print('check_counts: %d mismatch(es) on %d page(s)' % (len(problems), len(pages)))
        sys.exit(1)
    print('check_counts: declared numbers match the files (%d pages)' % len(pages))
