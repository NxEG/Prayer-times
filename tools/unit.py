# -*- coding: utf-8 -*-
"""Generic Prayer PDF-unit builder: spec dict -> PDF + cover + download page + card/xml/inlink."""
import json, re, os, shutil, subprocess, sys

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import pagegen

# Paths come from the environment so the toolchain runs from anywhere:
#   PRAYER_REPO    the site checkout (default: current directory)
#   PRAYER_COVERS  the cover generator directory (default: tools/covers)
REPO = os.environ.get('PRAYER_REPO') or os.getcwd()
WORK = os.environ.get('PRAYER_WORK') or os.path.join(COVERS if False else (os.environ.get('PRAYER_COVERS') or os.path.join(TOOLS,'covers')), '..', 'work')
WORK = os.path.abspath(WORK)
os.makedirs(WORK, exist_ok=True)
COVERS = os.environ.get('PRAYER_COVERS') or os.path.join(TOOLS, 'covers')
import datetime as _dt
from zoneinfo import ZoneInfo as _ZI
# publish date in Riyadh time, so a late-evening run never stamps yesterday.
# A rebuild replays the clock the published build used (BUILD_NOW), and this build writes its
# own clock down in data/build_now.json: a check that compares two builds made under two
# different clocks measures the clocks, not the pages.
_ENV_NOW = os.environ.get('BUILD_NOW')
TODAY = _ENV_NOW or _dt.datetime.now(_ZI('Asia/Riyadh')).date().isoformat()
BUILD_NOW_FILE = os.path.join(os.path.dirname(TOOLS), 'data', 'build_now.json')
if not _ENV_NOW:
    try:
        json.dump({'today': TODAY}, open(BUILD_NOW_FILE, 'w', encoding='utf-8'), ensure_ascii=False)
    except OSError:
        pass
MONTH_AR = 'ديسمبر'

# --- cover lines that quote the sheet's own text -------------------------------------------
# The cover promises «النص عربي مشكول» on every download page. On 30 Dec 2026 a cover line
# quoted Ala-Imran 147 with no vowel marks at all: the body was vocalised, the summary line on
# the cover was typed by hand. So a cover line that opens with one of the sheet's own texts is
# taken from that text instead of from the spec: the item text is copied from the source, so
# the diacritics are the source's and nobody retypes scripture.
_DIAC = re.compile(r"[\u064b-\u0652\u0670\u06d6-\u06ed]")
_LETTERS = re.compile(r"[^\u0621-\u064a]+")


def _norm_letters(t):
    return _LETTERS.sub("", _DIAC.sub("", t))


# The download page makes one claim about the text inside the file, and the claim has to match
# what the file actually carries (decision of 30 Dec 2026, main):
#   full    >= 0.40 diacritics per Arabic letter -> «النص عربي مشكول»
#   partial  > 0 and < 0.40                      -> «النص عربي بتشكيل جزئي كما في المصدر»
#   none    no diacritics at all                 -> «النص عربي»
# A unit declares its band with `tashkeel`, or with the older `vocalised: False` for `none`.
_VOCAL_TEXT = {"full": " مشكول", "partial": " بتشكيل جزئي كما في المصدر", "none": ""}
_BANDS = ("full", "partial", "none")


_DIACRE = re.compile("[\u064b-\u0652\u0670\u06d6-\u06ed]")
_ARRE = re.compile("[\u0621-\u064a]")


def tashkeel_ratio(items):
    """Diacritics per Arabic letter over the unit's own texts — measured, not declared."""
    diac = sum(len(_DIACRE.findall(i.get("text", ""))) for i in items)
    letters = sum(len(_ARRE.findall(i.get("text", ""))) for i in items)
    return (diac / letters) if letters else 0.0


def item_band(text):
    """One text's band, from its own diacritics per Arabic letter."""
    diac = len(_DIACRE.findall(text))
    letters = len(_ARRE.findall(text))
    r = (diac / letters) if letters else 0.0
    if r >= 0.40:
        return "full"
    return "partial" if r >= 0.05 else "none"


def _band(s):
    """The sheet's band is the WEAKEST text in it, never the average.

    full    every text >= 0.40 diacritics per letter
    partial every text > 0.05 and at least one below 0.40
    none    at least one text carries no marks at all

    Decision of 30 Dec 2026: an average lets one bare text hide behind two vocalised ones on
    the same sheet, and the reader reads the bare line, not the average.
    """
    order = {"none": 0, "partial": 1, "full": 2}
    bands = [item_band(i.get("text", "")) for i in s["items"]] or ["none"]
    return min(bands, key=lambda b: order[b])


def _vocalised_prefix(line, items):
    """The source's own characters for this cover line, taken from the item text.

    A cover line is the opening of one of the unit's texts, or a phrase from inside one
    («من كل شيطان وهامة» continues «أعيذك بكلمات الله التامة»). Either way the letters are
    matched against the item text and the characters returned are the item's own — the
    tashkeel is the source's, never typed here. A parenthetical note inside the text
    («بِاسْمِ اللهِ (ثلاثًا)، أَعُوذُ…») is skipped while matching and left out of the span,
    because the cover quotes the du'a, not the repetition note.
    """
    n = _norm_letters(line)
    if len(n) < 6:
        return None
    for text in items:
        hay, pos = [], []
        depth = 0
        for i, ch in enumerate(text):
            if ch in "(﴿【[":
                depth += 1
                continue
            if ch in ")﴾】]":
                depth = max(0, depth - 1)
                continue
            if depth or _DIAC.match(ch):
                continue
            if re.match(r"[\u0621-\u064a]", ch):
                hay.append(ch)
                pos.append(i)
        start = "".join(hay).find(n)
        if start < 0:
            continue
        i = pos[start]
        end = pos[start + len(n) - 1] + 1
        while end < len(text) and _DIAC.match(text[end]):
            end += 1                    # keep the vowel mark that sits on the last letter
        span = text[i:end]
        # drop any parenthetical that fell inside the span
        span = re.sub(r"\([^)]*\)", "", span)
        span = re.sub(r"\s+", " ", span).strip(" ،")
        return span
    return None


def _cover_lines(lines, items):
    out = []
    for line in lines:
        if _DIAC.search(line):
            out.append(line)
            continue
        pre = _vocalised_prefix(line, items)
        out.append(pre if pre else line)
    return out


def _sections(s):
    secs = list(s.get('sections', []))
    ps = s.get('page_section')
    if ps:
        d = {"h": ps['h']}
        if ps.get('brk'): d["brk"] = True
        if ps.get('p'): d["p"] = ps['p']
        if ps.get('ul'): d["ul"] = ps['ul']
        secs = secs + [d]
    return secs


def _fill_sections(secs, pages):
    """Same tokens the page uses, resolved for a file of this many pages."""
    PGW = {1:'صفحة واحدة',2:'صفحتان',3:'ثلاث صفحات',4:'أربع صفحات',5:'خمس صفحات',6:'ست صفحات'}.get(pages,'%d صفحات' % pages)
    DS = {1:'ورقة واحدة',2:'ورقتان',3:'ثلاث أوراق',4:'أربع أوراق',5:'خمس أوراق',6:'ست أوراق'}.get((pages+1)//2,'%d أوراق' % ((pages+1)//2))
    SS = {1:'ورقة واحدة',2:'ورقتان',3:'ثلاث أوراق',4:'أربع أوراق',5:'خمس أوراق',6:'ست أوراق'}.get(pages,'%d أوراق' % pages)
    CLAUSE = 'عدد الأوراق المطلوبة %s على الوجهين، أو %s على وجه واحد' % (DS, SS)
    def f(o):
        if isinstance(o, str):
            return (o.replace('{pages_word}', PGW).replace('{print_clause}', CLAUSE)
                     .replace('{sheets_ds_word}', DS).replace('{sheets_ss_word}', SS)
                     .replace('{sheets_word}', DS).replace('{pages}', str(pages)))
        if isinstance(o, list): return [f(x) for x in o]
        if isinstance(o, dict): return {k: f(v) for k, v in o.items()}
        return o
    return f(secs)


def _ar_date(iso):
    """2026-12-24 -> "24 ديسمبر 2026". The cover says تاريخ النشر, so the value must be the
    page's own publish date, not the day the file happened to be rebuilt."""
    import datetime
    months = ['يناير','فبراير','مارس','أبريل','مايو','يونيو','يوليو','أغسطس','سبتمبر','أكتوبر','نوفمبر','ديسمبر']
    try:
        d = datetime.date.fromisoformat(iso)
    except Exception:
        return iso
    return '%d %s %d' % (d.day, months[d.month-1], d.year)


# «تاريخ النشر: 28 ديسمبر 2026» at the end of a citation, with the full stop before it.
SRC_DATE = re.compile(r'\.?\s*تاريخ النشر\s*:?\s*\d{1,2}\s+\S+\s+\d{4}\s*$')


def build(s):
    pagegen.TODAY = TODAY
    os.chdir(REPO)
    slug = s['slug']
    url = 'https://prayertimessaudi.com/blog/%s.html' % slug
    pdfrel = '/blog/files/%s.pdf' % slug
    cover = '/blog/images/cover-%s.jpg' % slug

    # 1. PDF
    # «تاريخ النشر» can appear in more than one field of a spec (cover_meta, the
    # source line in method_ul, ...). Filling it in only one field shipped PDFs
    # whose source line printed the literal token: fill every field the same way.
    _AD = _ar_date(s.get('date_published') or TODAY)
    def _fd(o):
        if isinstance(o, str): return o.replace('{date}', _AD)
        if isinstance(o, list): return [_fd(x) for x in o]
        if isinstance(o, dict): return {k: _fd(v) for k, v in o.items()}
        return o
    spec = {
      "slug": slug, "cover_title": s['cover_title'], "cover_sub": s['cover_sub'],
      "chips": s['chips'], "cover_meta": s['cover_meta'].replace('{date}', _AD),
      "cover_list": _cover_lines(s['cover_list'], [i.get("text", "") for i in s['items']]), "warn": s['warn'],
      "items": s['items'], "sections": _sections(s),
      "method_p": s['method_p'], "method_ul": _fd(s['method_ul']),
      # the PDF is often what ranks, so it has to point back at its own page
      "src_box": s['src_box'] + '<br>صفحة الملف: prayertimessaudi.com/blog/%s.html' % slug,
      "tight": True,
      "tashkeel_band": _band(s),
    }
    if s.get("css_extra"): spec["css_extra"] = s["css_extra"]
    if s.get('big'): spec['big'] = True
    jp = os.path.join(WORK, '%s-pdf.json' % slug)
    json.dump(spec, open(jp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    # a tracked copy: tools/work is gitignored, so the guards had no spec to read on
    # a fresh clone and silently skipped the checks that depend on it
    os.makedirs(os.path.join(REPO, 'data', 'specs'), exist_ok=True)
    json.dump(spec, open(os.path.join(REPO, 'data', 'specs', '%s.json' % slug), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    subprocess.run([sys.executable, os.path.join(TOOLS, 'pdfgen.py'), jp], check=True, stdout=subprocess.DEVNULL)
    info = subprocess.run(['pdfinfo', os.path.join(WORK, '%s.pdf' % slug)], capture_output=True, text=True).stdout
    pages = int([l for l in info.splitlines() if l.startswith('Pages')][0].split()[1])
    # The PDF is rendered before the page, so {pages_word}/{print_clause} inside a
    # PDF section could not be filled on the first pass: the file then shipped with
    # a literal token in it. If any token is left, fill it now and render again.
    if '{' in json.dumps(spec.get('sections', []), ensure_ascii=False):
        spec['sections'] = _fill_sections(spec['sections'], pages)
        json.dump(spec, open(jp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        json.dump(spec, open(os.path.join(REPO, 'data', 'specs', '%s.json' % slug), 'w', encoding='utf-8'),
                  ensure_ascii=False, indent=1)
        subprocess.run([sys.executable, os.path.join(TOOLS, 'pdfgen.py'), jp], check=True, stdout=subprocess.DEVNULL)
        info = subprocess.run(['pdfinfo', os.path.join(WORK, '%s.pdf' % slug)], capture_output=True, text=True).stdout
        pages = int([l for l in info.splitlines() if l.startswith('Pages')][0].split()[1])
    os.makedirs('blog/files', exist_ok=True)
    shutil.copy(os.path.join(WORK, '%s.pdf' % slug), 'blog/files/%s.pdf' % slug)
    size = os.path.getsize('blog/files/%s.pdf' % slug)
    # «نحو 65 كيلوبايت» for a 67 KB file is not «نحو»: round to the nearest whole KB,
    # through the one function the index guard also calls (tools/sizes.py)
    from sizes import kb as _kb
    kb = _kb(size)

    # 2. cover
    cspec = {"site": "prayer", "name": "p-" + slug, "ill": "pdfdoc", "badge": "تحميل PDF",
             "title": s['c_title'], "sub": s['c_sub'], "cap1": "", "cap2": ""}
    json.dump(cspec, open(os.path.join(COVERS, 'spec-%s.json' % slug), 'w', encoding='utf-8'), ensure_ascii=False)
    subprocess.run([sys.executable, os.path.join(COVERS, 'mk.py'), os.path.join(COVERS, 'spec-%s.json' % slug)], check=True, capture_output=True)
    subprocess.run(['google-chrome', '--headless=new', '--no-sandbox', '--disable-gpu', '--hide-scrollbars',
                    '--force-device-scale-factor=1', '--window-size=1200,630',
                    '--screenshot=' + os.path.join(COVERS, 'p-%s.png' % slug), 'file://' + os.path.join(COVERS, 'p-%s.html' % slug)], check=True, capture_output=True)
    from PIL import Image
    im = Image.open(os.path.join(COVERS, 'p-%s.png' % slug)).convert('RGB')
    im.save('blog/images/cover-%s.jpg' % slug, quality=88, optimize=True, progressive=True)
    im.resize((600, 315), Image.LANCZOS).save('blog/images/thumb-%s.webp' % slug, quality=86, method=6)

    # 3. page
    existing = 'blog/%s.html' % slug
    if s.get('date_published'):
        DATE_PUB = s['date_published']
    elif os.path.exists(existing):
        m = re.search(r'"datePublished":"(\d{4}-\d{2}-\d{2})"', open(existing, encoding='utf-8').read())
        DATE_PUB = m.group(1) if m else TODAY
    else:
        DATE_PUB = TODAY
    if not s.get('date_modified'):
        raise SystemExit("spec %s has no date_modified: the page's own date is a fact the spec states, not the clock" % slug)
    DATE_MOD = s['date_modified']
    PGW = {1:'صفحة واحدة',2:'صفحتان',3:'ثلاث صفحات',4:'أربع صفحات',5:'خمس صفحات',6:'ست صفحات'}.get(pages,'%d صفحات' % pages)
    # sheets = physical paper. Double-sided halves the count, single-sided keeps it.
    SHEET_DS = {1:'ورقة واحدة',2:'ورقتان',3:'ثلاث أوراق',4:'أربع أوراق',5:'خمس أوراق',6:'ست أوراق'}.get((pages+1)//2, '%d أوراق' % ((pages+1)//2))
    SHEET_SS = {1:'ورقة واحدة',2:'ورقتان',3:'ثلاث أوراق',4:'أربع أوراق',5:'خمس أوراق',6:'ست أوراق'}.get(pages, '%d أوراق' % pages)
    PRINT_CLAUSE = 'عدد الأوراق المطلوبة %s على الوجهين، أو %s على وجه واحد' % (SHEET_DS, SHEET_SS)
    def fill(t):
        return (t.replace('{date}', _ar_date(DATE_PUB))
                 .replace('{pages_word}', PGW)
                 .replace('{print_clause}', PRINT_CLAUSE)
                 .replace('{sheets_ds_word}', SHEET_DS)
                 .replace('{sheets_ss_word}', SHEET_SS)
                 .replace('{sheets_word}', SHEET_DS)
                 .replace('{pages}', str(pages)))
    def deep(o):
        if isinstance(o, str): return fill(o)
        if isinstance(o, list): return [deep(x) for x in o]
        if isinstance(o, tuple): return tuple(deep(x) for x in o)
        if isinstance(o, dict): return {k: deep(v) for k, v in o.items()}
        return o
    s = deep(s)
    s['faq'] = [(fill(q), fill(a)) for q, a in s['faq']]
    s['whatsin'] = [fill(x) for x in s['whatsin']]
    s['howto'] = [fill(x) for x in s['howto']]
    TITLE, DESC, ALT, CRUMB = s['title'], s['desc'], s['alt'], s['crumb']
    lis = '\n'.join('<li><p class="dt">%s</p><p class="cnt">%s</p><p class="rf">%s</p></li>' % (o['text'], o.get('when',''), o['ref']) for o in s['items'])
    whatsin = ''.join('<p>%s</p>' % p for p in s['whatsin'])
    howto = ''.join('<li>%s</li>' % x for x in s['howto'])
    # A general slot for a one-line link inside the article body. It existed as hand-added
    # markup on adhkar-musiba until 27 Dec 2026, so a rebuild dropped it and the page could no
    # longer be reproduced from its source. One field serves any unit; a field per line would
    # grow a hand-edit and its own private key every time.
    inpage = '\n'.join('<p><a href="%s"><strong>%s</strong></a></p>' % (h, t)
                       for h, t in s.get('inpage_links', []))
    if inpage:
        # the published pages put one blank line between </ol> and the link, and none
        # between the link and the next heading
        inpage = '\n' + inpage
    faq_html = ''.join('<h3>%s</h3>\n<p>%s</p>' % (q, a) for q, a in s['faq'])
    # The source list names the source; it does not date it. Each spec used to end its first
    # source with «تاريخ النشر: {date}», which printed the article's own publish date inside
    # the citation, so a fatwa looked as if it had been published that day. The date already
    # stands in the article header; it is stripped here, in the builder, so every page gets it
    # and no spec has to be edited by hand.
    srcs = ''.join('<li>%s</li>' % SRC_DATE.sub('', x) for x in s['sources'])
    psec = ''
    if s.get('page_section'):
        _p = s['page_section']
        psec = '<section class="warnsec">\n<h2>%s</h2>\n' % _p['h']
        if _p.get('p'): psec += '<p>%s</p>\n' % _p['p']
        if _p.get('ul'): psec += '<ul>\n%s\n</ul>\n' % ''.join('<li>%s</li>' % x for x in _p['ul'])
        psec += '</section>\n'
    rel = ''.join('<li><a href="%s">%s</a></li>' % (h, l) for h, l in s['related'])
    BODY = '''
<nav class="breadcrumb" aria-label="مسار التنقل"><ol><li><a href="/">الرئيسية</a></li><li><a href="/blog.html">المدونة</a></li><li aria-current="page">%(crumb)s</li></ol></nav>
<article><h1>%(title)s</h1>
<p class="date-line">تاريخ النشر: <time datetime="%(today)s">%(today)s</time> · التصنيف: %(cat)s</p>
<p class="lead">%(lead)s</p>
<figure class="city-photo"><img fetchpriority="high" decoding="async" src="%(cover)s" width="1200" height="630" alt="%(alt)s"><figcaption>%(figcap)s</figcaption></figure>

<div class="dl"><a class="dl-btn" href="%(pdf)s" download>%(btn)s</a>
<p class="dl-meta">%(pages)d صفحات · A4 · نحو %(kb)d كيلوبايت · النص عربي%(vocal)s · بلا تسجيل ولا إعلانات داخل الملف</p></div>

<h2>ما في الملف</h2>
%(whatsin)s

<h2>%(lh2)s</h2>
<p>%(lintro)s</p>
<ol class="adhk">
%(lis)s
</ol>
%(inpage)s
<h2>كيف تستخدم الملف</h2>
<ul>
%(howto)s
</ul>

<h2>تنبيه على ما ليس في الورقة</h2>
<p>%(notin)s</p>

%(psec)s

<h2>المصدر والمنهج</h2>
<ul>
%(methodul)s
</ul>

<h2>أسئلة شائعة</h2>
%(faq)s

<h2>المصادر</h2>
<ul>
%(srcs)s
</ul>
<section><h2>مقالات أخرى</h2><ul class="links">%(rel)s</ul></section></article>
''' % dict(crumb=CRUMB, title=TITLE, today=DATE_PUB, lead=s['lead'], cover=cover, alt=ALT, figcap=s['figcap'],
           pdf=pdfrel, btn=s['btn'], pages=pages, kb=kb, vocal=_VOCAL_TEXT[_band(s)], whatsin=whatsin, lh2=s['lh2'], lintro=s['lintro'],
           lis=lis, howto=howto, notin=s['notin'], psec=psec, inpage=inpage,
           methodul=''.join('<li>%s</li>' % x for x in s['method_ul']), faq=faq_html, srcs=srcs, rel=rel,
           cat=s.get('cat', 'الأذكار'))

    # json.dumps, never %-formatting: a quote or a tag inside a string used to
    # produce a broken block, and two pages shipped that way
    def _t(x):
        return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', x)).strip()
    LD_ARTICLE = json.dumps({"@context":"https://schema.org","@type":"Article","@id":url+"#article",
        "headline":_t(TITLE),"mainEntityOfPage":url,"inLanguage":"ar",
        "datePublished":DATE_PUB,"dateModified":DATE_MOD,
        "image":"https://prayertimessaudi.com"+cover,
        "author":{"@id":"https://prayertimessaudi.com/#org"},
        "publisher":{"@id":"https://prayertimessaudi.com/#org"},
        "description":_t(DESC),"keywords":s['keywords']}, ensure_ascii=False)
    LD_CRUMB = json.dumps({"@context":"https://schema.org","@type":"BreadcrumbList","@id":url+"#breadcrumb",
        "itemListElement":[{"@type":"ListItem","position":1,"name":"الرئيسية","item":"https://prayertimessaudi.com/"},
        {"@type":"ListItem","position":2,"name":"المدونة","item":"https://prayertimessaudi.com/blog.html"},
        {"@type":"ListItem","position":3,"name":_t(CRUMB),"item":url}]}, ensure_ascii=False)
    LD_FAQ = json.dumps({"@context":"https://schema.org","@type":"FAQPage","mainEntity":[
        {"@type":"Question","name":_t(q),"acceptedAnswer":{"@type":"Answer","text":_t(a)}} for q, a in s['faq']]}, ensure_ascii=False)
    LD_ORG = json.dumps({"@context": "https://schema.org", "@type": "Organization", "@id": "https://prayertimessaudi.com/#org", "name": "مواقيت الصلاة", "url": "https://prayertimessaudi.com/", "logo": "https://prayertimessaudi.com/android-chrome-512x512.png"}, ensure_ascii=False)

    t = open('blog/times-differ-between-apps.html', encoding='utf-8').read()
    head = t[:t.index('</head>')]
    head = re.sub(r'<script type="application/ld\+json">.*?</script>', '', head, flags=re.S)
    head = re.sub(r'<title>.*?</title>', '<title>%s</title>' % TITLE, head, flags=re.S)
    head = re.sub(r'<meta name="description" content="[^"]*">', '<meta name="description" content="%s">' % DESC, head)
    head = re.sub(r'<link rel="canonical" href="[^"]*">', '<link rel="canonical" href="%s">' % url, head)
    head = head.replace('https://prayertimessaudi.com/blog/times-differ-between-apps.html', url)
    head = head.replace('/blog/images/cover-times-differ.jpg', cover)
    for pat, val in [('og:title', TITLE), ('twitter:title', TITLE), ('og:description', DESC), ('twitter:description', DESC),
                     ('og:image:alt', ALT), ('twitter:image:alt', ALT)]:
        head = re.sub(r'(<meta (?:property|name)="%s" content=")[^"]*(")' % pat, lambda m: m.group(1) + val + m.group(2), head)
    head += '<script type="application/ld+json">%s</script>\n<script type="application/ld+json">%s</script>\n<script type="application/ld+json">%s</script>\n<script type="application/ld+json">%s</script>\n' % (LD_ARTICLE, LD_CRUMB, LD_FAQ, LD_ORG)
    head += '</head>'

    prev = open('blog/adhkar-nawm-istiyqaz.html', encoding='utf-8').read()
    m = re.search(r'<style>main>article\{max-width:760px.*?</style>', prev, re.S)
    if m:
        head = head.replace('<style>main>article{max-width:760px;margin-inline:auto}</style>', m.group(0))

    tail = t[t.index('</main>'):]
    BODY = fill(BODY)
    page = head + '\n<body>' + t[t.index('<svg width="0"'):t.index('<main id="main">')] + '<main id="main">\n' + BODY + tail
    open('blog/%s.html' % slug, 'w', encoding='utf-8').write(page)

    # Re-inject the links other units declare into THIS page: writing the page from its
    # spec wipes them, and on 24 Dec 2026 that silently deleted a real internal link.
    _re = os.path.join(os.path.dirname(TOOLS), 'scripts', 'inject_inlinks.py')
    if os.path.exists(_re):
        subprocess.run([sys.executable, _re, '--page', 'blog/%s.html' % slug],
                       check=False, stdout=subprocess.DEVNULL)


    # 4. card + sitemap + inlink
    # the card is refreshed on every build: a card that still carries the old
    # count is exactly the defect this builder is meant to prevent
    is_new = slug not in open('articles.xml', encoding='utf-8').read()
    pagegen.add_card(slug, 'thumb-%s.webp' % slug, ALT, TITLE, s['card_desc'], DATE_MOD)
    if is_new:
        pagegen.add_xml(slug, TODAY)
        pagegen.add_inlink(s['inlink'], s['inlink_label'], '/blog/%s.html' % slug, s['inlink_after'])
    # the numbers the page states must be the numbers the file has: three times in
    # one day a unit grew and the prose did not follow. This fails the build.
    chk = subprocess.run([sys.executable, os.path.join(os.path.dirname(TOOLS), 'scripts', 'check_counts.py'),
                          'blog/%s.html' % slug], capture_output=True, text=True)
    if chk.returncode:
        sys.stderr.write(chk.stdout + chk.stderr)
        raise SystemExit('unit.py: the page states a number its own file does not have (%s)' % slug)
    # a rebuild must move articles.xml's lastmod with the page's own dateModified
    ax = 'articles.xml'
    if os.path.exists(ax):
        t = open(ax, encoding='utf-8').read()
        t2 = re.sub(r'(<loc>[^<]*/blog/%s\.html</loc><lastmod>)[^<]*(</lastmod>)' % re.escape(slug),
                    r'\g<1>' + DATE_MOD + r'\g<2>', t)
        if t2 != t:
            open(ax, 'w', encoding='utf-8').write(t2)
    print(json.dumps({'slug': slug, 'pages': pages, 'bytes': size, 'kb_shown': kb,
                      'published': DATE_PUB, 'modified': DATE_MOD, 'page_len': len(page)}, ensure_ascii=False))
    return kb, pages, size
