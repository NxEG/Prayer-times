#!/usr/bin/env python3
"""Build the sunrise page: today's sunrise for the twelve main cities, a full
month sunrise calendar for each, and a print PDF per city.

Run:  python3 scripts/build_sunrise.py [slug ...]
      SKIP_PDF=1 python3 scripts/build_sunrise.py
"""
import datetime
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_src = open(os.path.join(ROOT, "scripts", "update_times.py"), encoding="utf-8").read()
_cut = _src.index("PRE = {")
_ns = {"__file__": os.path.join(ROOT, "scripts", "update_times.py"), "__name__": "sunmod"}
exec(compile(_src[:_cut], "update_times.py", "exec"), _ns)
META = _ns["META"]
_times = _ns["_times"]
f12 = _ns["f12"]
_hm = _ns["_hm"]

SITE = "https://prayertimessaudi.com"
CITIES = ["riyadh", "jeddah", "mecca", "al-madina", "dammam", "khobar",
          "tabuk", "abha", "buraydah", "khamis-mushayt", "hail", "najran"]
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
MONTH = (TODAY.year, TODAY.month)


def ar(x):
    # Western numerals, matching every other page on the site
    return str(x)


def h24(t):
    return int(t[:2]) * 60 + int(t[3:5])


def dur(m):
    h, mi = divmod(int(m), 60)
    return f"{ar(h)}:{ar(mi):0>2}".replace(":", ":")


def month_rows(slug, year, month):
    c = META[slug]
    out = []
    d = datetime.date(year, month, 1)
    while d.month == month:
        t = _times(d.year, d.month, d.day, c["lat"], c["lon"], 3)
        sunrise = _hm(t["sunrise"])
        maghrib = _hm(t["maghrib"])
        out.append({"d": d, "sunrise": f12(sunrise), "sr": sunrise,
                    "day": maghrib_minus(h24(sunrise), h24(maghrib))})
        d += datetime.timedelta(days=1)
    return out


def maghrib_minus(sr, mg):
    m = mg - sr
    h, mi = divmod(m, 60)
    return f"{ar(h)} س {ar(mi):0>2} د".replace(":0", ":").replace("د ", "د")


def today_row(slug):
    c = META[slug]
    t = _times(TODAY.year, TODAY.month, TODAY.day, c["lat"], c["lon"], 3)
    return f12(_hm(t["sunrise"]))


def page(rows_by_city):
    head = open(os.path.join(ROOT, "scripts", "_shell_head.html"), encoding="utf-8").read()
    foot = open(os.path.join(ROOT, "scripts", "_shell_foot.html"), encoding="utf-8").read()
    url = f"{SITE}/sunrise-times-saudi-arabia.html"
    title = "وقت الشروق في المدن السعودية: جدول الشهر كامل لكل مدينة"
    desc = ("وقت الشروق في 12 مدينة سعودية اليوم، وجدول شروق شهر ديسمبر 2026 كامل لكل مدينة "
            "بطريقة أم القرى، مع طول النهار وملف PDF للطباعة.")
    head = re.sub(r"<title>.*?</title>", f"<title>{title}</title>", head, flags=re.S)
    head = re.sub(r'<meta name="description" content=".*?">',
                  f'<meta name="description" content="{desc}">', head, count=1, flags=re.S)
    head = re.sub(r'<link rel="canonical" href=".*?">', f'<link rel="canonical" href="{url}">', head, count=1)
    head = re.sub(r'<meta property="og:url" content=".*?">', f'<meta property="og:url" content="{url}">', head)
    head = re.sub(r'<meta property="og:title" content=".*?">', f'<meta property="og:title" content="{title}">', head, count=1)
    head = re.sub(r'<meta property="og:description" content=".*?">', f'<meta property="og:description" content="{desc}">', head, count=1)
    head = re.sub(r'<meta name="twitter:title" content=".*?">', f'<meta name="twitter:title" content="{title}">', head, count=1)
    head = re.sub(r'<meta name="twitter:description" content=".*?">', f'<meta name="twitter:description" content="{desc}">', head, count=1)
    head = head.replace('assets/og-default.png', 'assets/og-sunrise-saudi.png')
    head = re.sub(r'<script type="application/ld\+json">.*?</script>', "", head, flags=re.S)
    ld = [
        {"@context": "https://schema.org", "@type": "Article", "headline": title, "inLanguage": "ar",
         "description": desc, "url": url, "datePublished": "2026-12-10", "dateModified": TODAY.isoformat(),
         "image": SITE + "/assets/og-sunrise-saudi.png",
         "author": {"@id": "https://prayertimessaudi.com/#org"},
         "publisher": {"@id": "https://prayertimessaudi.com/#org"}},
        {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "الرئيسية", "item": SITE + "/"},
            {"@type": "ListItem", "position": 2, "name": "وقت الشروق", "item": url}]},
        {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": "وقت الشروق في الرياض اليوم؟",
             "acceptedAnswer": {"@type": "Answer", "text": f"شروق الرياض اليوم {today_row('riyadh')} بتوقيت السعودية، ويتضمن الجدول في الصفحة الشهر كاملًا."}},
            {"@type": "Question", "name": "ما الفرق بين وقت الشروق ووقت الفجر؟",
             "acceptedAnswer": {"@type": "Answer", "text": "الفجر هو بداية الإمساك، والشروق هو طلوع قرص الشمس ونهاية وقت صلاة الفجر. ويبلغ الفاصل بينهما في الرياض نحو ساعة وعشرين دقيقة خلال ديسمبر."}},
            {"@type": "Question", "name": "كيف يتغير طول النهار في ديسمبر؟",
             "acceptedAnswer": {"@type": "Answer", "text": "يقصر النهار من أول ديسمبر حتى 21 ديسمبر، ثم يبدأ في الطول مرة أخرى. ويتضمن الجدول في الصفحة طول النهار لكل يوم."}}]},
    ]
    # the #org node must live on the page: publisher/author reference it by @id and
    # @id references do not resolve across pages
    ld.append({'@context': 'https://schema.org', '@type': 'Organization', '@id': 'https://prayertimessaudi.com/#org', 'name': 'مواقيت الصلاة', 'url': 'https://prayertimessaudi.com/', 'logo': 'https://prayertimessaudi.com/android-chrome-512x512.png'})
    head = head.replace("</head>", "".join(
        f'<script type="application/ld+json">{json.dumps(o, ensure_ascii=False)}</script>' for o in ld) + "</head>")
    # the FAQ in the JSON-LD must also be visible on the page (Google requires it)
    _faq = [o for o in ld if o.get("@type") == "FAQPage"][0]["mainEntity"]
    faq_section = "<section>\n<h2>أسئلة شائعة</h2>\n" + "\n".join(
        '<h3>%s</h3>\n<p>%s</p>' % (q["name"], q["acceptedAnswer"]["text"]) for q in _faq) + "\n</section>\n"

    today_rows = "".join(
        f'<tr><td><a href="/prayer-times-{s}.html">{META[s]["name"]}</a></td>'
        f'<td>{today_row(s)}</td><td>{META[s]["region"]}</td></tr>' for s in CITIES)
    sections = []
    for s in CITIES:
        rows = rows_by_city[s]
        body = "".join(
            f'<tr><td>{ar(r["d"].day)}</td><td>{r["sunrise"]}</td><td>{r["day"]}</td></tr>' for r in rows)
        sections.append(f"""<section id="{s}">
<h2>وقت الشروق في {META[s]['name']} — {MONTHS[MONTH[1]-1]} {ar(MONTH[0])}</h2>
<p>وقت شروق {META[s]['name']} اليوم {today_row(s)}. ويتضمن الجدول أدناه شروق كل يوم في الشهر وطول النهار،
مع <a href="/downloads/sunrise-{MONTH[0]}-{MONTH[1]:02d}-{s}-a4.pdf" download>ملف PDF للطباعة</a>.</p>
<div class="table-wrap"><table>
<caption>وقت الشروق وطول النهار في {META[s]['name']} — {MONTHS[MONTH[1]-1]} {ar(MONTH[0])}</caption>
<thead><tr><th>اليوم</th><th>الشروق</th><th>طول النهار</th></tr></thead>
<tbody>{body}</tbody></table></div>
</section>""")

    return head + f"""<main id="main">
<article>
<nav class="breadcrumb" aria-label="مسار التنقل"><ol><li><a href="{SITE}/">الرئيسية</a></li><li aria-current="page">وقت الشروق</li></ol></nav>
<h1>وقت الشروق في المدن السعودية</h1>
<p class="date-line">آخر تحديث: <time datetime="{TODAY.isoformat()}">{ar(TODAY.day)} {MONTHS[TODAY.month-1]} {ar(TODAY.year)}</time></p>
<p class="lead">وقت الشروق هو اللحظة التي يظهر فيها قرص الشمس فوق الأفق، وينتهي عندها وقت صلاة الفجر. تعرض هذه الصفحة
شروق اليوم في الرياض ({today_row('riyadh')})، وشروق 11 مدينة أخرى، وجدول شهر {MONTHS[MONTH[1]-1]} كاملًا لكل مدينة
بطريقة أم القرى، مع طول النهار وملف PDF قابل للطباعة.</p>

<section>
<h2>شروق اليوم في 12 مدينة</h2>
<div class="table-wrap"><table>
<caption>وقت الشروق اليوم {ar(TODAY.day)} {MONTHS[TODAY.month-1]} {ar(TODAY.year)}</caption>
<thead><tr><th>المدينة</th><th>الشروق</th><th>المنطقة</th></tr></thead>
<tbody>{today_rows}</tbody></table></div>
</section>

<section>
<h2>كيف تقرأ الجدول</h2>
<p>عمود الشروق هو وقت ظهور القرص فوق الأفق، وعمود طول النهار هو الفاصل بين الشروق والمغرب في اليوم نفسه. والفاصل بين
الفجر والشروق ليس ثابتًا: يبلغ في الرياض خلال ديسمبر نحو ساعة وعشرين دقيقة، ويتغير مع تعاقب الفصول.</p>
<p>الشروق ليس وقت صلاة في نفسه، لكنه يحدد آخر وقت صلاة الفجر، ويُستعمل في حساب وقت صلاة الضحى وفي وقت الإمساك عند
بعض الناس. والأرقام هنا محسوبة بطريقة أم القرى كما في بقية الموقع، وقد تختلف دقيقة عن تقويم آخر.</p>
</section>

{''.join(sections)}

<section>
<h2>ملاحظة على التقويم</h2>
<p>هذه الجداول لشهر {MONTHS[MONTH[1]-1]} {ar(MONTH[0])}، وتُحدَّث مع تحديث بيانات الموقع. وإذا لم تجد مدينتك في القائمة،
فإن المدن السبعين كلها موجودة في <a href="/prayer-times-saudi-arabia.html">صفحة مواقيت الصلاة</a>، وفي كل صفحة مدينة
وقت الشروق اليومي وطول النهار.</p>
</section>
{faq_section}
</article>
</main>""" + foot


PDF_CSS = """
@page { size: A4; margin: 0; }
* { box-sizing: border-box; margin: 0; padding: 0; }
html, body { width: 210mm; height: 297mm; }
body { font-family: 'Noto Naskh Arabic', serif; color: #1b2b26; direction: rtl; background: #fff;
       -webkit-print-color-adjust: exact; print-color-adjust: exact; }
.sheet { width: 210mm; height: 297mm; padding: 10mm 10mm 8mm; display: flex; flex-direction: column; }
.head { background: #0d4a3a; color: #fff; border-radius: 4mm; padding: 5mm 7mm 4.5mm; }
.head .brand { font-family: 'Noto Sans Arabic', sans-serif; font-size: 8.5pt; opacity: .82; }
.head h1 { font-family: 'Noto Sans Arabic', sans-serif; font-size: 19pt; font-weight: 700; margin-top: 1.2mm; line-height: 1.15; }
.head .sub { font-size: 10.5pt; opacity: .95; margin-top: .8mm; }
.head .gold { margin-top: 1.6mm; font-size: 10pt; color: #f0d68a; font-family: 'Noto Sans Arabic', sans-serif; }
table { width: 100%; border-collapse: collapse; margin-top: 3mm; font-size: 9.8pt; line-height: 1.1; }
thead th { background: #0d4a3a; color: #fff; font-family: 'Noto Sans Arabic', sans-serif; font-size: 8.4pt;
           font-weight: 600; padding: 1.5mm 1mm; border: .3mm solid #0d4a3a; }
tbody td { padding: 1.15mm 1mm; text-align: center; border: .25mm solid #dfe6e2; }
tbody tr:nth-child(even) td { background: #f5f8f6; }
.foot { margin-top: auto; padding-top: 3mm; border-top: .3mm solid #dfe6e2; font-size: 8.4pt; color: #4a5b54;
        display: flex; justify-content: space-between; gap: 6mm; }
.foot .note { max-width: 118mm; line-height: 1.5; }
.foot .url { font-family: 'Noto Sans Arabic', sans-serif; font-size: 8.2pt; color: #0d4a3a; direction: ltr; }
"""


def pdf_html(slug, rows):
    body = "".join(f'<tr><td>{ar(r["d"].day)}</td><td>{r["sunrise"]}</td><td>{r["day"]}</td></tr>' for r in rows)
    c = META[slug]
    return f"""<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8">
<style>{PDF_CSS}</style></head><body><div class="sheet">
<div class="head"><div class="brand">مواقيت الصلاة في السعودية</div>
<h1>وقت الشروق — {c['name']}</h1>
<div class="sub">{c['region']}</div>
<div class="gold">{MONTHS[MONTH[1]-1]} {ar(MONTH[0])} · تقويم أم القرى</div></div>
<table><thead><tr><th>اليوم</th><th>الشروق</th><th>طول النهار</th></tr></thead><tbody>{body}</tbody></table>
<div class="foot"><div class="note">وقت الشروق هو طلوع قرص الشمس، وينتهي عنده وقت صلاة الفجر.
والأرقام محسوبة بطريقة أم القرى، وقد تختلف دقيقة عن بعض التقاويم.</div>
<div class="url">prayertimessaudi.com</div></div></div></body></html>"""


def render(html_path, pdf_path):
    subprocess.run(["google-chrome", "--headless=new", "--disable-gpu", "--no-sandbox",
                    "--no-pdf-header-footer", "--run-all-compositor-stages-before-draw",
                    "--virtual-time-budget=4000", f"--print-to-pdf={pdf_path}", "file://" + html_path],
                   check=True, capture_output=True, timeout=180)


def main():
    rows = {s: month_rows(s, *MONTH) for s in CITIES}
    with open(os.path.join(ROOT, "sunrise-times-saudi-arabia.html"), "w", encoding="utf-8") as fh:
        fh.write(page(rows))
    print("page written", len(rows))
    if os.environ.get("SKIP_PDF"):
        return
    os.makedirs(os.path.join(ROOT, "downloads"), exist_ok=True)
    os.makedirs("/tmp/sunprint", exist_ok=True)
    for s in CITIES:
        hp = f"/tmp/sunprint/{s}.html"
        with open(hp, "w", encoding="utf-8") as fh:
            fh.write(pdf_html(s, rows[s]))
        pp = os.path.join(ROOT, "downloads", f"sunrise-{MONTH[0]}-{MONTH[1]:02d}-{s}-a4.pdf")
        if os.path.exists(pp) and os.path.getsize(pp) > 40000:
            continue
        render(hp, pp)
        print(f"{s:16s} {os.path.getsize(pp)//1024} KB")


if __name__ == "__main__":
    main()
