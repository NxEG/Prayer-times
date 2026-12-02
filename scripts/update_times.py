#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# Daily prayer-times updater for prayertimessaudi.com (GitHub Actions cron).
# Fetches the current month from Aladhan (calendarByCity, method 4 = Umm al-Qura)
# and rewrites the marked blocks in the static pages, then the workflow commits.
# No secrets needed: read-only public API + GITHUB_TOKEN for the push.
import json, os, re, sys, time, urllib.request, urllib.parse, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
META = json.load(open(os.path.join(ROOT, "scripts", "cities-meta.json"), encoding="utf-8"))
NOW = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=3)))  # Asia/Riyadh
TODAY = NOW.date()
ARM = ["يناير","فبراير","مارس","أبريل","مايو","يونيو","يوليو","أغسطس","سبتمبر","أكتوبر","نوفمبر","ديسمبر"]
KEYS = ("Fajr","Sunrise","Dhuhr","Asr","Maghrib","Isha")
AR = {"Fajr":"الفجر","Sunrise":"الشروق","Dhuhr":"الظهر","Asr":"العصر","Maghrib":"المغرب","Isha":"العشاء"}

def fetch(slug, c):
    base = "https://api.aladhan.com/v1/calendarByCity/%d/%d?country=%s&method=4" % (TODAY.year, TODAY.month, urllib.parse.quote(c.get("country") or "SA"))
    if c.get("lat") is not None and c.get("lon") is not None:
        # real coordinates (official Umm al-Qura city list or cross-checked geocode); never geocode by name
        url = "https://api.aladhan.com/v1/calendar/%d/%d?latitude=%s&longitude=%s&method=4&timezonestring=Asia/Riyadh" % (TODAY.year, TODAY.month, c["lat"], c["lon"])
    elif c.get("addr"):
        url = "https://api.aladhan.com/v1/calendarByAddress/%d/%d?address=%s&method=4" % (TODAY.year, TODAY.month, urllib.parse.quote(c["addr"]))
    else:
        url = base + "&city=" + urllib.parse.quote(c.get("en") or c["name"])
    for attempt in range(3):
        try:
            with urllib.request.urlopen(url, timeout=30) as r:
                return json.load(r)["data"]
        except Exception as e:
            print("retry", slug, e); time.sleep(3)
    raise SystemExit("fetch failed: " + slug)

def f12(hhmm):
    h, m = int(hhmm[:2]), hhmm[3:5]
    if h == 12: return "12:%s م" % m
    if h > 12:  return "%d:%s م" % (h-12, m)
    if h == 0:  return "12:%s ص" % m
    return "%d:%s ص" % (h, m)

def mins(t): return int(t[:2])*60 + int(t[3:5])

DATA = {}
for slug, c in META.items():
    days = fetch(slug, c)
    td = days[TODAY.day-1]
    DATA[slug] = {"t": {k: td["timings"][k][:5] for k in KEYS}, "days": days,
                  "hijri": td["date"]["hijri"], "wd": td["date"]["hijri"]["weekday"]["ar"]}
    time.sleep(0.4)
greg = "%d %s %d" % (TODAY.day, ARM[TODAY.month-1], TODAY.year)
iso = TODAY.isoformat()
HJ = DATA["riyadh"]["hijri"]; WD = DATA["riyadh"]["wd"]
dateline = '<p class="date-line">%s <time datetime="%s">%s</time> الموافق %s %s %s هـ</p>' % (
    WD, iso, greg, HJ["day"], HJ["month"]["ar"], HJ["year"])

def today_rows(slug):
    t = DATA[slug]["t"]; out = []
    for k in KEYS:
        label = ("اذان " + AR[k]) if k != "Sunrise" else "الشروق"
        cell = '<td><time datetime="%s">%s</time></td>' % (t[k], f12(t[k]))
        if k == "Sunrise":
            out.append("<tr><th scope=\"row\">الشروق</th>%s</tr>" % cell)
        else:
            out.append('<tr data-prayer="%s" data-name="%s" data-t="%sT%s:00+03:00"><th scope="row">%s</th>%s</tr>' % (k, AR[k], iso, t[k], label, cell))
    return "\n".join(out)

def month_rows(slug):
    out = []
    for d in DATA[slug]["days"]:
        day = int(d["date"]["gregorian"]["day"]); tm = d["timings"]
        cls = ' class="is-today"' if day == TODAY.day else ""
        cells = "".join("<td>%s</td>" % f12(tm[k][:5]) for k in KEYS)
        out.append("<tr%s><th scope=\"row\">%d %s</th>%s</tr>" % (cls, day, ARM[TODAY.month-1], cells))
    return "\n".join(out)

def swap(path, tag, new):
    s = open(path, encoding="utf-8").read()
    pat = "<!--%s:START-->.*?<!--%s:END-->" % (tag, tag)
    if not re.search(pat, s, flags=re.S): return False
    s = re.sub(pat, "<!--%s:START-->%s<!--%s:END-->" % (tag, new, tag), s, flags=re.S)
    open(path, "w", encoding="utf-8").write(s); return True

def retime_dates(path):
    s = open(path, encoding="utf-8").read()
    s = re.sub(r'<p class="date-line">.*?</p>', lambda m: dateline, s)
    open(path, "w", encoding="utf-8").write(s)

def lead(slug):
    c = META[slug]; n = c["name"]; t = DATA[slug]["t"]
    dh, dm = divmod(mins(t["Maghrib"]) - mins(t["Sunrise"]), 60)
    return ('<p class="lead">في %s يؤذَّن لصلاة الفجر اليوم %s الساعة %s، وتشرق الشمس الساعة %s، ويؤذَّن للمغرب الساعة %s، '
            'فيكون طول النهار من الشروق إلى الغروب %d ساعة و%d دقيقة. تُحسب هذه الأوقات بتقويم أم القرى المعتمد في المملكة، '
            'وتتغير بضع دقائق من يوم لآخر، ولذلك تُحدَّث الصفحة كل يوم.</p>' % (n, greg, f12(t["Fajr"]), f12(t["Sunrise"]), f12(t["Maghrib"]), dh, dm))

def toptable(slugs, h2text, caption):
    rows = "\n".join('<tr><th scope="row"><a href="/prayer-times-%s.html">%s</a></th>%s</tr>' % (
        s, META[s]["name"], "".join("<td>%s</td>" % f12(DATA[s]["t"][k]) for k in KEYS)) for s in slugs if s in DATA)
    return ('<section><h2>' + h2text + '</h2><div class="table-wrap"><table><caption>' + caption + '</caption>'
            '<thead><tr><th scope="col">المدينة</th><th scope="col">الفجر</th><th scope="col">الشروق</th>'
            '<th scope="col">الظهر</th><th scope="col">العصر</th><th scope="col">المغرب</th><th scope="col">العشاء</th></tr></thead>'
            '<tbody>\n%s\n</tbody></table></div></section>' % rows)

def swap_top(path, slugs):
    # preserve the existing h2, refresh only the caption date and the rows
    s = open(path, encoding="utf-8").read()
    m = re.search(r'<!--TOP:START--><section><h2>(.*?)</h2>.*?<caption>(.*?)</caption>', s, flags=re.S)
    if not m: return False
    h2text = m.group(1)
    caption = re.sub(r'\d{1,2} \S+ \d{4}', greg, m.group(2))
    return swap(path, "TOP", toptable(slugs, h2text, caption))

METHOD_ANS = "تعتمد الصفحة تقويم أم القرى، وهو التقويم الرسمي في المملكة العربية السعودية. يبدأ الفجر عند زاوية 18.5 درجة تحت الأفق، ويكون العشاء بعد المغرب بتسعين دقيقة، وتصبح المدة مئة وعشرين دقيقة في شهر رمضان."

def faq_block(n, t):
    d1 = "<details><summary>متى أذان الفجر في %s اليوم؟</summary><p>يؤذَّن للفجر في %s اليوم %s الساعة %s، وتشرق الشمس الساعة %s.</p></details>" % (n, n, greg, f12(t["Fajr"]), f12(t["Sunrise"]))
    d2 = "<details><summary>متى أذان المغرب في %s اليوم؟</summary><p>يؤذَّن للمغرب في %s اليوم الساعة %s، ويؤذَّن للعشاء الساعة %s.</p></details>" % (n, n, f12(t["Maghrib"]), f12(t["Isha"]))
    d3 = "<details><summary>ما طريقة حساب أوقات الصلاة في هذه الصفحة؟</summary><p>%s</p></details>" % METHOD_ANS
    return d1 + d2 + d3

def refresh_head(path, desc=None):
    s = open(path, encoding="utf-8").read()
    if desc:
        for pat in (r'(<meta name="description" content=")[^"]*(")',
                    r'(<meta property="og:description" content=")[^"]*(")',
                    r'(<meta name="twitter:description" content=")[^"]*(")'):
            s = re.sub(pat, lambda m: m.group(1) + desc + m.group(2), s)
        s = re.sub(r'("description":")[^"]*(",\s*"inLanguage")', lambda m: m.group(1) + desc + m.group(2), s, count=1)
    s = re.sub(r'"dateModified":"\d{4}-\d{2}-\d{2}"', '"dateModified":"%s"' % iso, s)
    open(path, "w", encoding="utf-8").write(s)

def city_desc(n, t):
    return "اذان %s اليوم: الفجر %s، الظهر %s، العصر %s، المغرب %s، العشاء %s حسب تقويم أم القرى." % (
        n, f12(t["Fajr"]), f12(t["Dhuhr"]), f12(t["Asr"]), f12(t["Maghrib"]), f12(t["Isha"]))

changed = 0
for slug, c in META.items():
    p = os.path.join(ROOT, "prayer-times-%s.html" % slug)
    if not os.path.exists(p): continue
    old = open(p, encoding="utf-8").read()
    fig = re.search(r'<figure class="city-photo">.*?</figure>\n?', old, flags=re.S)
    daily = (dateline + "\n" + (fig.group(0) if fig else "") + lead(slug) + "\n"
             '<section id="today"><h2>اذان %s</h2><p id="next-prayer" class="next" aria-live="polite"></p>'
             '<div class="table-wrap"><table><caption>مواقيت الصلاة في %s بتاريخ %s (تقويم أم القرى)</caption>'
             '<thead><tr><th scope="col">الصلاة</th><th scope="col">الوقت</th></tr></thead><tbody>\n%s\n</tbody></table></div></section>\n'
             % (c["name"], c["name"], greg, today_rows(slug)))
    month = ('<section id="month"><h2>مواقيت الصلاة في %s لشهر %s %d</h2><div class="table-wrap"><table>'
             '<thead><tr><th scope="col">اليوم</th><th scope="col">الفجر</th><th scope="col">الشروق</th>'
             '<th scope="col">الظهر</th><th scope="col">العصر</th><th scope="col">المغرب</th><th scope="col">العشاء</th></tr></thead><tbody>\n%s\n</tbody></table></div></section>'
             % (c["name"], ARM[TODAY.month-1], TODAY.year, month_rows(slug)))
    ok1 = swap(p, "DAILY", daily); ok2 = swap(p, "MONTH", month); ok3 = swap(p, "FAQ", faq_block(c["name"], DATA[slug]["t"]))
    if ok1 and ok2:
        changed += 1
        refresh_head(p, city_desc(c["name"], DATA[slug]["t"]))
        s = open(p, encoding="utf-8").read()
        s = re.sub(r'يؤذَّن للفجر في [^"<]*?ص، وتشرق الشمس الساعة [^"<]*?\.',
                   "يؤذَّن للفجر في %s اليوم %s الساعة %s، وتشرق الشمس الساعة %s." % (c["name"], greg, f12(DATA[slug]["t"]["Fajr"]), f12(DATA[slug]["t"]["Sunrise"])), s)
        s = re.sub(r'يؤذَّن للمغرب في [^"<]*?م، ويؤذَّن للعشاء الساعة [^"<]*?\.',
                   "يؤذَّن للمغرب في %s اليوم الساعة %s، ويؤذَّن للعشاء الساعة %s." % (c["name"], f12(DATA[slug]["t"]["Maghrib"]), f12(DATA[slug]["t"]["Isha"])), s)
        open(p, "w", encoding="utf-8").write(s)
print("city pages updated:", changed)

# homepage: hero Riyadh card, maghrib line, TOP table
hp = os.path.join(ROOT, "index.html")
s = open(hp, encoding="utf-8").read()
hero = ('<section id="today" class="hero-card"><h2>اذان الرياض اليوم</h2><p id="next-prayer" class="next" aria-live="polite"></p>'
        '<div class="table-wrap"><table><caption>مواقيت الصلاة في الرياض بتاريخ %s (تقويم أم القرى)</caption>'
        '<thead><tr><th scope="col">الصلاة</th><th scope="col">الوقت</th></tr></thead><tbody>\n%s\n</tbody></table></div></section>' % (greg, today_rows("riyadh")))
s = re.sub(r'<section id="today" class="hero-card">.*?</section>', lambda m: hero, s, flags=re.S)
mag = ('<section><h2>اذان المغرب اليوم في السعودية</h2><p>يدخل وقت المغرب عند غروب الشمس. اليوم %s يؤذَّن للمغرب في الرياض الساعة %s، '
       'وفي جدة الساعة %s، وفي مكة المكرمة الساعة %s، وفي الدمام الساعة %s، حسب تقويم أم القرى.</p></section>'
       % (greg, f12(DATA["riyadh"]["t"]["Maghrib"]), f12(DATA["jeddah"]["t"]["Maghrib"]),
          f12(DATA["mecca"]["t"]["Maghrib"]), f12(DATA["dammam"]["t"]["Maghrib"])))
s = re.sub(r'<section><h2>اذان المغرب اليوم في السعودية</h2>.*?</section>', lambda m: mag, s, flags=re.S)
s = re.sub(r'<p class="date-line">.*?</p>', lambda m: dateline, s)
open(hp, "w", encoding="utf-8").write(s)
refresh_head(hp)
POP = ("riyadh","jeddah","mecca","al-madina","dammam","taif","buraydah","tabuk","khobar","abha","hail","jazan")
swap_top(hp, POP)

# national page
np_ = os.path.join(ROOT, "prayer-times-saudi-arabia.html")
if os.path.exists(np_):
    s = open(np_, encoding="utf-8").read()
    s = re.sub(r'<p class="date-line">.*?</p>', lambda m: dateline, s)
    s = re.sub(r'<p>يدخل وقت المغرب عند غروب الشمس، وتختلف دقيقته.*?</p>',
               '<p>يدخل وقت المغرب عند غروب الشمس، وتختلف دقيقته من مدينة لأخرى. اليوم يؤذَّن للمغرب في الرياض الساعة %s، وفي جدة الساعة %s، وفي الدمام الساعة %s.</p>'
               % (f12(DATA["riyadh"]["t"]["Maghrib"]), f12(DATA["jeddah"]["t"]["Maghrib"]), f12(DATA["dammam"]["t"]["Maghrib"])), s, flags=re.S)
    open(np_, "w", encoding="utf-8").write(s)
    swap_top(np_, sorted(DATA))
    refresh_head(np_, "مواقيت الصلاة اليوم %s في أهم مدن السعودية: اذان المغرب في الرياض %s، والفجر %s، حسب تقويم الأقرى." % (
        greg, f12(DATA["riyadh"]["t"]["Maghrib"]), f12(DATA["riyadh"]["t"]["Fajr"])))

# region hubs: TIMES-DATA carries the member list
for fn in os.listdir(ROOT):
    if not fn.startswith("region-") or not fn.endswith(".html"): continue
    p = os.path.join(ROOT, fn); s = open(p, encoding="utf-8").read()
    m = re.search(r'<!--TIMES-DATA (\{.*?\})-->', s, flags=re.S)
    if not m: continue
    members = [x[0] for x in json.loads(m.group(1))["cities"]]
    swap_top(p, members)
    retime_dates(p)
    s2 = open(p, encoding="utf-8").read()
    for pat in (r'(<meta name="description" content="[^"]*?)\d{1,2} \S+ \d{4}',
                r'(<meta property="og:description" content="[^"]*?)\d{1,2} \S+ \d{4}',
                r'(<meta name="twitter:description" content="[^"]*?)\d{1,2} \S+ \d{4}'):
        s2 = re.sub(pat, lambda m: m.group(1) + greg, s2)
    s2 = re.sub(r'"dateModified":"\d{4}-\d{2}-\d{2}"', '"dateModified":"%s"' % iso, s2)
    open(p, "w", encoding="utf-8").write(s2)

# sitemap lastmod for daily pages
for sm in ("sitemap.xml", "cities.xml", "cities-prayertimes-sitemap.xml"):
    p = os.path.join(ROOT, sm)
    if os.path.exists(p):
        s = open(p, encoding="utf-8").read()
        s = re.sub(r"<lastmod>\d{4}-\d{2}-\d{2}</lastmod>", "<lastmod>%s</lastmod>" % iso, s)
        open(p, "w", encoding="utf-8").write(s)
print("done", iso)
