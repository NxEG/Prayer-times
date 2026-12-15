#!/usr/bin/env python3
"""Monthly prayer-times sheet: one printable A4 PDF per city, plus an index page.

Run:  python3 scripts/build_monthly_pdf.py
      SKIP_PDF=1 python3 scripts/build_monthly_pdf.py
The sheet is built for the current month, so rerunning on the first of a month
rolls it over. Old months' files are removed so the repo does not grow.
"""
import datetime
import json
import os
import re
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_src = open(os.path.join(ROOT, "scripts", "update_times.py"), encoding="utf-8").read()
_cut = _src.index("PRE = {")
_ns = {"__file__": os.path.join(ROOT, "scripts", "update_times.py"), "__name__": "m"}
exec(compile(_src[:_cut], "update_times.py", "exec"), _ns)
META = _ns["META"]
_times = _ns["_times"]
f12 = _ns["f12"]
_hm = _ns["_hm"]

SITE = "https://prayertimessaudi.com"
MONTHS = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو",
          "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"]
AR = str.maketrans("0123456789", "0123456789")
RIYADH = datetime.timezone(datetime.timedelta(hours=3))


def _today():
    """Today in Asia/Riyadh, never the runner's UTC date.

    GitHub's runner is UTC, so between 21:00 and 24:00 UTC it is already the next
    day in Riyadh; date.today() there built yesterday's pages while the sitemap
    stamp wrote Riyadh's date. BUILD_TODAY still overrides for tests.
    """
    v = os.environ.get("BUILD_TODAY")
    return datetime.date.fromisoformat(v) if v else datetime.datetime.now(RIYADH).date()


TODAY = _today()
Y, M = TODAY.year, TODAY.month
TAG = f"{Y}-{M:02d}"


def ar(x):
    # Western numerals, matching every other page on the site
    return str(x)


def days_of_month():
    d = datetime.date(Y, M, 1)
    out = []
    while d.month == M:
        out.append(d)
        d += datetime.timedelta(days=1)
    return out


DAYS = days_of_month()


def city_rows(slug):
    c = META[slug]
    rows = []
    for d in DAYS:
        t = _times(d.year, d.month, d.day, c["lat"], c["lon"], 3)
        rows.append({"d": d, "fajr": f12(_hm(t["fajr"])), "sunrise": f12(_hm(t["sunrise"])),
                     "dhuhr": f12(_hm(t["dhuhr"])), "asr": f12(_hm(t["asr"])),
                     "maghrib": f12(_hm(t["maghrib"])), "isha": f12(_hm(t["maghrib"], 90))})
    return rows


CSS = """
@page { size: A4; margin: 0; }
* { box-sizing: border-box; margin: 0; padding: 0; }
html, body { width: 210mm; height: 297mm; }
body { font-family: 'Noto Naskh Arabic', serif; color: #1b2b26; direction: rtl; background: #fff;
       -webkit-print-color-adjust: exact; print-color-adjust: exact; }
.sheet { width: 210mm; height: 297mm; padding: 9mm 9mm 7mm; display: flex; flex-direction: column; }
.head { background: #0d4a3a; color: #fff; border-radius: 4mm; padding: 4.5mm 6mm 4mm; }
.head .brand { font-family: 'Noto Sans Arabic', sans-serif; font-size: 8pt; opacity: .82; }
.head h1 { font-family: 'Noto Sans Arabic', sans-serif; font-size: 17pt; font-weight: 700; margin-top: 1mm; line-height: 1.15; }
.head .gold { margin-top: 1.2mm; font-size: 9.4pt; color: #f0d68a; font-family: 'Noto Sans Arabic', sans-serif; }
table { width: 100%; border-collapse: collapse; margin-top: 2.5mm; font-size: 8.6pt; line-height: 1.08; }
thead th { background: #0d4a3a; color: #fff; font-family: 'Noto Sans Arabic', sans-serif; font-size: 7.6pt;
           font-weight: 600; padding: 1.2mm .8mm; border: .25mm solid #0d4a3a; }
tbody td { padding: .75mm .8mm; text-align: center; border: .25mm solid #dfe6e2; }
tbody tr:nth-child(even) td { background: #f5f8f6; }
.foot { margin-top: auto; padding-top: 2.5mm; border-top: .3mm solid #dfe6e2; font-size: 7.8pt; color: #4a5b54;
        display: flex; justify-content: space-between; gap: 5mm; }
.foot .url { font-family: 'Noto Sans Arabic', sans-serif; color: #0d4a3a; direction: ltr; }
"""


def pdf_html(slug, rows):
    c = META[slug]
    body = "".join(
        f'<tr><td>{ar(r["d"].day)}</td><td>{r["fajr"]}</td><td>{r["sunrise"]}</td><td>{r["dhuhr"]}</td>'
        f'<td>{r["asr"]}</td><td>{r["maghrib"]}</td><td>{r["isha"]}</td></tr>' for r in rows)
    return f"""<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8"><style>{CSS}</style></head>
<body><div class="sheet"><div class="head"><div class="brand">مواقيت الصلاة في السعودية</div>
<h1>مواقيت الصلاة — {c['name']}</h1>
<div class="gold">{MONTHS[M-1]} {ar(Y)} · تقويم أم القرى · العشاء = المغرب + 90 دقيقة</div></div>
<table><thead><tr><th>اليوم</th><th>الفجر</th><th>الشروق</th><th>الظهر</th><th>العصر</th><th>المغرب</th><th>العشاء</th></tr></thead>
<tbody>{body}</tbody></table>
<div class="foot"><div>الأوقات بتوقيت السعودية وحسب تقويم أم القرى، ويُحسب العصر على ظل المثل، وقد تختلف دقيقة عن بعض التقاويم.</div>
<div class="url">prayertimessaudi.com</div></div></div></body></html>"""


def render(hp, pp):
    subprocess.run(["google-chrome", "--headless=new", "--disable-gpu", "--no-sandbox",
                    "--no-pdf-header-footer", "--run-all-compositor-stages-before-draw",
                    "--virtual-time-budget=4000", f"--print-to-pdf={pp}", "file://" + hp],
                   check=True, capture_output=True, timeout=180)


def ics_window():
    """First and last day the published .ics calendars actually cover, read from the files.

    The copy on this page must describe the file a visitor downloads, so the dates come
    from the .ics itself and not from a number written into the template.
    """
    import glob
    for path in sorted(glob.glob(os.path.join(ROOT, "downloads", "prayer-times-*.ics"))):
        try:
            raw = open(path, encoding="utf-8").read()
        except OSError:
            continue
        days = re.findall(r"^DTSTART;TZID=Asia/Riyadh:(\d{8})T", raw, re.M)
        if not days:
            continue
        f = datetime.date(int(days[0][:4]), int(days[0][4:6]), int(days[0][6:]))
        l = datetime.date(int(days[-1][:4]), int(days[-1][4:6]), int(days[-1][6:]))
        return f, l, (l - f).days + 1
    return None


def long_ar(d):
    return f"{ar(d.day)} {MONTHS[d.month - 1]} {ar(d.year)}"


def built_date():
    """The day this month's PDFs were built, recorded once so the page stops moving with the clock."""
    rec = os.path.join(ROOT, "downloads", "prayer-times-%s.built" % TAG)
    try:
        return open(rec, encoding="utf-8").read().strip()
    except OSError:
        d = TODAY.isoformat()
        open(rec, "w", encoding="utf-8").write(d + "\n")
        return d


def index_page(cities):
    head = open(os.path.join(ROOT, "scripts", "_shell_head.html"), encoding="utf-8").read()
    foot = open(os.path.join(ROOT, "scripts", "_shell_foot.html"), encoding="utf-8").read()
    url = f"{SITE}/prayer-times-monthly-pdf.html"
    PRIMARY = f"{SITE}/monthly-prayer-times-pdf.html"
    title = f"مواقيت الصلاة الشهرية PDF لكل مدينة سعودية — {MONTHS[M-1]} {Y}"
    desc = (f"جدول مواقيت الصلاة لشهر {MONTHS[M-1]} {Y} جاهز للطباعة، ملف PDF لكل مدينة من 72 مدينة "
            "بطريقة أم القرى: الفجر والشروق والظهر والعصر والمغرب والعشاء.")
    head = re.sub(r"<title>.*?</title>", f"<title>{title}</title>", head, flags=re.S)
    head = re.sub(r'<meta name="description" content=".*?">', f'<meta name="description" content="{desc}">', head, count=1, flags=re.S)
    # the primary monthly-calendar page is /monthly-prayer-times-pdf.html (approved 14 Dec);
    # this generated page keeps responding but consolidates into it, so the nightly build
    # cannot re-split the pair with a self-canonical
    head = re.sub(r'<link rel="canonical" href=".*?">', f'<link rel="canonical" href="{PRIMARY}">', head, count=1)
    head = re.sub(r'<meta property="og:url" content=".*?">', f'<meta property="og:url" content="{url}">', head)
    head = re.sub(r'<meta property="og:title" content=".*?">', f'<meta property="og:title" content="{title}">', head, count=1)
    head = re.sub(r'<meta property="og:description" content=".*?">', f'<meta property="og:description" content="{desc}">', head, count=1)
    head = head.replace('assets/og-default.png', 'assets/og-monthly-pdf.png')
    head = re.sub(r'<script type="application/ld\+json">.*?</script>', "", head, flags=re.S)
    built = built_date()
    ld = [{"@context": "https://schema.org", "@type": "CollectionPage", "name": title,
           "inLanguage": "ar", "url": url, "description": desc,
           "datePublished": "2026-12-10", "dateModified": built,
           "isPartOf": {"@type": "WebSite", "name": "مواقيت الصلاة في السعودية", "url": SITE + "/"}}]
    head = head.replace("</head>", "".join(
        f'<script type="application/ld+json">{json.dumps(o, ensure_ascii=False)}</script>' for o in ld) + "</head>")
    win = ics_window()
    if win:
        win_from, win_to, win_days = long_ar(win[0]), long_ar(win[1]), win[2]
    else:
        win_from, win_to, win_days = long_ar(TODAY), long_ar(TODAY), 0
    rows = "".join(
        f'<tr><td><a href="/prayer-times-{s}.html">{META[s]["name"]}</a></td><td>{META[s]["region"]}</td>'
        f'<td><a href="/downloads/prayer-times-{TAG}-{s}.pdf" download>PDF</a></td>'
        f'<td><a href="/downloads/prayer-times-{s}.ics" download>تقويم .ics</a></td></tr>' for s in cities)
    return head + f"""<main id="main"><article>
<nav class="breadcrumb" aria-label="مسار التنقل"><ol><li><a href="{SITE}/">الرئيسية</a></li><li aria-current="page">مواقيت الصلاة الشهرية PDF</li></ol></nav>
<h1>مواقيت الصلاة الشهرية PDF لكل مدينة</h1>
<p class="date-line">ملفات شهر {MONTHS[M-1]} {ar(Y)} — آخر تحديث: <time datetime="{built}">{ar(int(built[8:10]))} {MONTHS[int(built[5:7])-1]} {ar(int(built[0:4]))}</time></p>
<p class="lead">جدول مواقيت الصلاة لشهر {MONTHS[M-1]} {ar(Y)} كاملًا، وملف PDF لكل مدينة من 72 مدينة سعودية، يتضمن
الفجر والشروق والظهر والعصر والمغرب والعشاء لكل يوم، وجاهز للطباعة على ورقة A4. الأوقات محسوبة بطريقة أم القرى،
والعشاء بعد المغرب بتسعين دقيقة لأن الشهر ليس رمضان.</p>
<section>
<h2>حمّل جدول مدينتك</h2>
<div class="table-wrap"><table><caption>مواقيت الصلاة {MONTHS[M-1]} {ar(Y)} — ملف PDF لكل مدينة</caption>
<thead><tr><th>المدينة</th><th>المنطقة</th><th>ملف PDF</th><th>تقويم .ics</th></tr></thead><tbody>{rows}</tbody></table></div>
</section>
<section>
<h2>أضف المواقيت لتقويمك</h2>
<p>لكل مدينة ملف <code>.ics</code>: حمّله ثم افتحه، فيُضاف إلى تقويم جوجل أو تقويم آبل، ويتضمن الفجر والظهر والعصر
والمغرب والعشاء كل يوم من {win_from} إلى {win_to} ({ar(win_days)} يومًا). ويُحدَّث الملف تلقائيًا قبل انتهاء مدته،
ويحتفظ دائمًا بما لا يقل عن 25 يومًا قادمة، فلا يتوقف التقويم.</p>
<h2>ماذا يتضمن الملف</h2>
<p>الملف صفحة واحدة تتضمن {ar(len(DAYS))} صفًا، صفًّا لكل يوم في الشهر، وسبعة أعمدة: الفجر، والشروق، والظهر، والعصر،
والمغرب، والعشاء، واليوم. ولا يحتوي على زخرفة أو صور، لأنه مُعدّ للطباعة على ورق أبيض عادي وللتعليق في البيت أو المسجد.</p>
<p>الأوقات محسوبة بطريقة أم القرى كما في بقية صفحات الموقع، وقد تختلف دقيقة عن تقويم آخر. والمرجع عند الاختلاف أذان بلدك.</p>
</section>
</article></main>""" + foot


def main():
    cities = sorted(META.keys(), key=lambda s: META[s]["name"])
    dl = os.path.join(ROOT, "downloads")
    os.makedirs(dl, exist_ok=True)
    os.makedirs("/tmp/mprint", exist_ok=True)
    # drop earlier months so the repo does not grow
    for fn in os.listdir(dl):
        m = re.match(r"prayer-times-(\d{4}-\d{2})-.+\.pdf$", fn)
        if m and m.group(1) != TAG:
            os.remove(os.path.join(dl, fn))
    if not os.environ.get("SKIP_PDF"):
        for s in cities:
            pp = os.path.join(dl, f"prayer-times-{TAG}-{s}.pdf")
            if os.path.exists(pp) and os.path.getsize(pp) > 40000:
                continue
            rows = city_rows(s)
            hp = f"/tmp/mprint/{s}.html"
            with open(hp, "w", encoding="utf-8") as fh:
                fh.write(pdf_html(s, rows))
            render(hp, pp)
    finish(cities)


def refresh_primary_page():
    """Keep /monthly-prayer-times-pdf.html (the primary calendar hub) in step with the
    month this run just built: point its PDF links at the current month's files, give each
    row an .ics link, and move its own dateModified to the day its content changed."""
    fp = os.path.join(ROOT, "monthly-prayer-times-pdf.html")
    if not os.path.exists(fp):
        return
    s = open(fp, encoding="utf-8").read()
    tag = f"{Y}-{M:02d}"
    orig = s
    s = re.sub(r"/downloads/prayer-times-\d{4}-\d{2}-([a-z-]+)\.pdf",
               lambda m: f"/downloads/prayer-times-{tag}-{m.group(1)}.pdf", s)

    def add_ics(m):
        cell = m.group(0)
        if ".ics" in cell:
            return cell
        slug = m.group(1)
        return cell[:-len("</td>")] + f' · <a href="/downloads/prayer-times-{slug}.ics" download>‎.ics</a></td>'

    s = re.sub(r'<td><a href="/downloads/prayer-times-\d{4}-\d{2}-([a-z-]+)\.pdf" download>[^<]*</a></td>',
               add_ics, s)
    # The visible "last updated" line and dateModified may move ONLY when this run actually
    # changed the hub's own content. A nightly run that changes nothing must leave both alone;
    # otherwise the page claims a change that never happened.
    if s != orig:
        today = TODAY.isoformat()
        s = re.sub(r'"dateModified":\s*"\d{4}-\d{2}-\d{2}"', f'"dateModified": "{today}"', s)
        # the visible stamp carries whatever text it had before, so rewrite the whole element
        s = re.sub(r'<time datetime="\d{4}-\d{2}-\d{2}">[^<]*</time>',
                   f'<time datetime="{today}">{today}</time>', s)
        open(fp, "w", encoding="utf-8").write(s)
        print("primary calendar hub refreshed ->", tag, today)
    # keep sitemap.xml's lastmod for the primary page equal to that page's own dateModified,
    # read from the page itself, so the pair can never drift apart again
    m = re.search(r'"dateModified"\s*:\s*"(\d{4}-\d{2}-\d{2})"', s)
    if m:
        sm = os.path.join(ROOT, "sitemap.xml")
        if os.path.exists(sm):
            x = open(sm, encoding="utf-8").read()
            nx = re.sub(r'(<loc>%s/monthly-prayer-times-pdf\.html</loc><lastmod>)[0-9-]*' % SITE,
                        lambda mm: mm.group(1) + m.group(1), x)
            if nx != x:
                open(sm, "w", encoding="utf-8").write(nx)
                print("sitemap lastmod for the primary calendar page ->", m.group(1))


def finish(cities):
    html = index_page(cities)
    with open(os.path.join(ROOT, "prayer-times-monthly-pdf.html"), "w", encoding="utf-8") as fh:
        fh.write(html)
    refresh_primary_page()
    # keep the sitemap entry in step with the page's own dateModified, never with today
    sx = os.path.join(ROOT, "articles.xml")
    built = built_date()
    if os.path.exists(sx):
        x = open(sx, encoding="utf-8").read()
        nx = re.sub(r'(<loc>%s/prayer-times-monthly-pdf\.html</loc><lastmod>)[0-9-]*' % SITE, lambda m: m.group(1) + built, x)
        if nx != x:
            open(sx, "w", encoding="utf-8").write(nx)
            print("articles.xml lastmod for the monthly page ->", built)
    print("cities", len(cities), "tag", TAG)


if __name__ == "__main__":
    main()
