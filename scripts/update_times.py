#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# Daily prayer-times updater for prayertimessaudi.com (GitHub Actions cron).
# Fetches the current month from Aladhan (calendarByCity, method 4 = Umm al-Qura)
# and rewrites the marked blocks in the static pages, then the workflow commits.
# No secrets needed: read-only public API + GITHUB_TOKEN for the push.
import json, os, re, sys, time, hashlib, subprocess, urllib.request, urllib.parse, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
META = json.load(open(os.path.join(ROOT, "scripts", "cities-meta.json"), encoding="utf-8"))
PROV = json.load(open(os.path.join(ROOT, "scripts", "city-coordinates-provenance.json"), encoding="utf-8"))
NOW = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=3)))  # Asia/Riyadh
TODAY = NOW.date()
ARM = ["يناير","فبراير","مارس","أبريل","مايو","يونيو","يوليو","أغسطس","سبتمبر","أكتوبر","نوفمبر","ديسمبر"]
KEYS = ("Fajr","Sunrise","Dhuhr","Asr","Maghrib","Isha")
AR = {"Fajr":"الفجر","Sunrise":"الشروق","Dhuhr":"الظهر","Asr":"العصر","Maghrib":"المغرب","Isha":"العشاء"}


# ---- local Umm al-Qura calculation (one path; verified against the official table) ----
# Port of the imsakiya script served on ramadan-imsakiya.html: Fajr 18.5 deg, Isha Maghrib+90
# (Maghrib+120 during Ramadan), Asr at shadow = 1x + noon shadow.
import math

def _rad(d): return d * math.pi / 180.0
def _deg(r): return r * 180.0 / math.pi

def _jd(y, m, d):
    if m <= 2:
        y -= 1; m += 12
    A = y // 100; B = 2 - A + A // 4
    return math.floor(365.25 * (y + 4716)) + math.floor(30.6001 * (m + 1)) + d + B - 1524.5

def _sun(J):
    D = J - 2451545.0
    g = (357.529 + 0.98560028 * D) % 360
    q = (280.459 + 0.98564736 * D) % 360
    L = (q + 1.915 * math.sin(_rad(g)) + 0.020 * math.sin(_rad(2 * g))) % 360
    e = 23.439 - 0.00000036 * D
    RA = _deg(math.atan2(math.cos(_rad(e)) * math.sin(_rad(L)), math.cos(_rad(L)))) / 15
    RA = ((RA % 24) + 24) % 24
    dec = _deg(math.asin(math.sin(_rad(e)) * math.sin(_rad(L))))
    EqT = q / 15 - RA
    EqT = ((EqT + 12) % 24 + 24) % 24 - 12
    return {"dec": dec, "eqt": EqT}

def _times(y, m, d, lat, lon, tz):
    noon = _jd(y, m, d) + 0.5
    s0 = _sun(noon)
    dhuhr = 12 + tz - lon / 15 - s0["eqt"]
    def at(angle, direction):
        t = dhuhr
        for _ in range(3):
            sv = _jd(y, m, d) + t / 24 - tz / 24
            sd = _sun(sv)
            cosH = (-math.sin(_rad(angle)) - math.sin(_rad(lat)) * math.sin(_rad(sd["dec"]))) / (math.cos(_rad(lat)) * math.cos(_rad(sd["dec"])))
            if cosH > 1 or cosH < -1:
                return None
            t = dhuhr + direction * _deg(math.acos(cosH)) / 15
        return t
    fajr = at(18.5, -1); sunrise = at(0.833, -1); maghrib = at(0.833, 1)
    sa = _sun(_jd(y, m, d) + dhuhr / 24 - tz / 24)
    alt = _deg(math.atan(1 / (1 + math.tan(_rad(abs(lat - sa["dec"]))))))
    asr = dhuhr
    for _ in range(3):
        sv = _jd(y, m, d) + asr / 24 - tz / 24
        sd = _sun(sv)
        cosH = (math.sin(_rad(alt)) - math.sin(_rad(lat)) * math.sin(_rad(sd["dec"]))) / (math.cos(_rad(lat)) * math.cos(_rad(sd["dec"])))
        asr = dhuhr + _deg(math.acos(cosH)) / 15
    return {"fajr": fajr, "sunrise": sunrise, "dhuhr": dhuhr, "asr": asr, "maghrib": maghrib}

def _hm(t, add=0):
    if t is None: return "--:--"
    t += (add or 0) / 60.0
    tot = int(round(t * 60)) % 1440
    return "%02d:%02d" % (tot // 60, tot % 60)

def _month_dates(y, m):
    """Hijri/gregorian day mapping only. Times are never taken from the API.
    If the API is unreachable the run continues from the local Umm al-Qura table."""
    if os.environ.get("PRAYER_FORCE_LOCAL_DATES"):
        print("date source: forced local table (test)")
        return _local_dates(y, m)
    url = ("https://api.aladhan.com/v1/calendar/%d/%d?latitude=24.67&longitude=46.69&method=4&timezonestring=Asia/Riyadh" % (y, m))
    for attempt in range(2):
        try:
            with urllib.request.urlopen(url, timeout=20) as r:
                return json.load(r)["data"]
        except Exception as e:
            print("date source retry", attempt + 1, e); time.sleep(2)
    print("date source unavailable: falling back to the local Umm al-Qura table")
    return _local_dates(y, m)


# Umm al-Qura month starts (gregorian y, m, d, hijri year, hijri month) for the years the site
# will ever render. Used only when the date-mapping API cannot be reached; times never come from it.
HIJRI_TABLE = [[2025, 1, 1, 1446, 7], [2025, 1, 31, 1446, 8], [2025, 3, 1, 1446, 9], [2025, 3, 30, 1446, 10], [2025, 4, 29, 1446, 11], [2025, 5, 28, 1446, 12], [2025, 6, 26, 1447, 1], [2025, 7, 26, 1447, 2], [2025, 8, 24, 1447, 3], [2025, 9, 23, 1447, 4], [2025, 10, 23, 1447, 5], [2025, 11, 22, 1447, 6], [2025, 12, 21, 1447, 7], [2026, 1, 20, 1447, 8], [2026, 2, 18, 1447, 9], [2026, 3, 20, 1447, 10], [2026, 4, 18, 1447, 11], [2026, 5, 18, 1447, 12], [2026, 6, 16, 1448, 1], [2026, 7, 15, 1448, 2], [2026, 8, 14, 1448, 3], [2026, 9, 12, 1448, 4], [2026, 10, 12, 1448, 5], [2026, 11, 11, 1448, 6], [2026, 12, 10, 1448, 7], [2027, 1, 9, 1448, 8], [2027, 2, 8, 1448, 9], [2027, 3, 9, 1448, 10], [2027, 4, 8, 1448, 11], [2027, 5, 7, 1448, 12], [2027, 6, 6, 1449, 1], [2027, 7, 5, 1449, 2], [2027, 8, 3, 1449, 3], [2027, 9, 2, 1449, 4], [2027, 10, 1, 1449, 5], [2027, 10, 31, 1449, 6], [2027, 11, 29, 1449, 7], [2027, 12, 29, 1449, 8], [2028, 1, 28, 1449, 9], [2028, 2, 26, 1449, 10], [2028, 3, 27, 1449, 11], [2028, 4, 26, 1449, 12], [2028, 5, 25, 1450, 1], [2028, 6, 24, 1450, 2], [2028, 7, 23, 1450, 3], [2028, 8, 22, 1450, 4], [2028, 9, 20, 1450, 5], [2028, 10, 19, 1450, 6], [2028, 11, 18, 1450, 7], [2028, 12, 17, 1450, 8]]
HIJRI_AR = ["مُحَرَّم", "صَفَر", "رَبيع الأوّل", "رَبيع الثاني", "جُمادى الأولى", "جُمادى الآخرة",
            "رَجَب", "شَعْبان", "رَمَضان", "شَوّال", "ذوالقعدة", "ذوالحجة"]
WD_AR = ["الاثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة", "السبت", "الأحد"]

def _local_dates(y, m):
    import datetime as _dt, calendar as _cal
    starts = sorted(HIJRI_TABLE)
    out = []
    for day in range(1, _cal.monthrange(y, m)[1] + 1):
        cur = _dt.date(y, m, day)
        best = None
        for gy, gm, gd, hy, hm in starts:
            if _dt.date(gy, gm, gd) <= cur:
                best = (gy, gm, gd, hy, hm)
            else:
                break
        if best is None:
            raise SystemExit("hijri table does not cover %s" % cur)
        hday = (cur - _dt.date(best[0], best[1], best[2])).days + 1
        out.append({"date": {"gregorian": {"day": str(day)},
                             "hijri": {"day": str(hday),
                                       "month": {"number": str(best[4]), "ar": HIJRI_AR[best[4] - 1]},
                                       "year": str(best[3]),
                                       "weekday": {"ar": WD_AR[cur.weekday()]}}}})
    return out

def city_days(c, y, m, dates):
    lat, lon = c.get("lat"), c.get("lon")
    if lat is None or lon is None:
        raise SystemExit("no coordinates for " + str(c.get("name")))
    out = []
    for dm in dates:
        day = int(dm["date"]["gregorian"]["day"])
        t = _times(y, m, day, lat, lon, 3)
        ramadan = int(dm["date"]["hijri"]["month"]["number"]) == 9
        tm = {"Fajr": _hm(t["fajr"]), "Sunrise": _hm(t["sunrise"]), "Dhuhr": _hm(t["dhuhr"]),
              "Asr": _hm(t["asr"]), "Maghrib": _hm(t["maghrib"]), "Isha": _hm(t["maghrib"], 120 if ramadan else 90)}
        out.append({"date": dm["date"], "timings": tm})
    return out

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

def main():
    DATES = _month_dates(TODAY.year, TODAY.month)
    def _site_pages():
        """Every HTML page that can appear in a sitemap: root pages and blog/*.html."""
        out = []
        for dirpath, dirnames, filenames in os.walk(ROOT):
            dirnames[:] = [d for d in dirnames if not d.startswith(".") and d not in ("deploy", "assets", "images", "node_modules")]
            for fn in filenames:
                if fn.endswith(".html"):
                    out.append(os.path.relpath(os.path.join(dirpath, fn), ROOT).replace(os.sep, "/"))
        return sorted(out)

    PRE = {fn: hashlib.sha256(open(os.path.join(ROOT, fn), "rb").read()).hexdigest() for fn in _site_pages()}
    DATA = {}
    for slug, c in META.items():
        days = city_days(c, TODAY.year, TODAY.month, DATES)
        td = days[TODAY.day-1]
        DATA[slug] = {"t": {k: td["timings"][k] for k in KEYS}, "days": days,
                      "hijri": td["date"]["hijri"], "wd": WD_AR[TODAY.weekday()]}
    greg = "%d %s %d" % (TODAY.day, ARM[TODAY.month-1], TODAY.year)
    iso = TODAY.isoformat()
    HJ = DATA["riyadh"]["hijri"]
    # the Hijri library spells Wednesday and Sunday without the hamza (الاربعاء / الاحد);
    # the site's own corrected list wins so the visible stamp matches the rest of the page
    WD = WD_AR[TODAY.weekday()]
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

    def clock_minutes(text):
        """Read f12()'s own output back to minutes. The guard that keeps <time datetime>
    and the visible text from ever disagreeing: Google reads the attribute, the
    visitor reads the text, and two different times on one row is worse than none."""
        m = re.match(r"^(\d{1,2}):(\d{2}) (ص|م)$", text)
        if not m:
            raise SystemExit("month_rows: cannot read back %r" % text)
        h, mi, half = int(m.group(1)), int(m.group(2)), m.group(3)
        if h == 12:
            h24 = 0 if half == "ص" else 12
        else:
            h24 = h + 12 if half == "م" else h
        return h24 * 60 + mi


    def month_rows(slug):
        out = []
        for d in DATA[slug]["days"]:
            g = d["date"]["gregorian"]
            day = int(g["day"]); tm = d["timings"]
            iso = "%04d-%02d-%02d" % (int(g["year"]), int(g["month"]["number"]), day)
            cls = ' class="is-today"' if day == TODAY.day else ""
            cells = []
            for k in KEYS:
                raw, text = tm[k][:5], f12(tm[k][:5])
                if clock_minutes(text) != mins(raw):
                    raise SystemExit("month_rows: %s %s %s text %r disagrees with %s"
                                     % (slug, iso, k, text, raw))
                cells.append('<td><time datetime="%s">%s</time></td>' % (raw, text))
            out.append('<tr%s><th scope="row"><time datetime="%s">%d %s</time></th>%s</tr>'
                       % (cls, iso, day, ARM[TODAY.month-1], "".join(cells)))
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

    def _where(c):
        """The city's own coordinates and region, so its sentences cannot be shared with another city."""
        reg = (c.get("region") or "").strip()
        if reg and not reg.lstrip("ال").startswith("منطقة"):
            reg = "منطقة %s" % reg
        lat = ("%.2f درجة شمالًا" % c["lat"]) if c.get("lat") is not None else ""
        if lat and reg: return "%s في %s" % (lat, reg)
        return lat or reg or c["name"]

    def lead(slug):
        c = META[slug]; n = c["name"]; t = DATA[slug]["t"]
        dh, dm = divmod(mins(t["Maghrib"]) - mins(t["Sunrise"]), 60)
        return ('<p class="lead">في %s يؤذَّن لصلاة الفجر اليوم %s الساعة %s، وتشرق الشمس الساعة %s، ويؤذَّن للمغرب الساعة %s، '
                'فيكون طول النهار من الشروق إلى الغروب %d ساعة و%d دقيقة. أوقات %s محسوبة بتقويم أم القرى '
                'على إحداثيات %s، وتتغير بضع دقائق من يوم لآخر، ولذلك تُحدَّث صفحة %s كل يوم.</p>'
                % (n, greg, f12(t["Fajr"]), f12(t["Sunrise"]), f12(t["Maghrib"]), dh, dm, n,
                   _where(c), n))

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

    def method_ans(n, t):
        """One answer per city: its region, its latitude and today's own times, so no
    two city pages carry the same sentence."""
        c = next((m for m in META.values() if m["name"] == n), None)
        _reg = (c.get("region") or "").strip() if c else ""
        if _reg and not _reg.lstrip("ال").startswith("منطقة"):
            _reg = "منطقة %s" % _reg
        region = _reg
        lat = ("%.2f درجة شمالًا" % c["lat"]) if c else ""
        where = "، ".join([x for x in (region, lat) if x])
        fajr = f12(t["Fajr"][:5]); sunrise = f12(t["Sunrise"][:5])
        return ("في %s%s تُحسب الأوقات بتقويم أم القرى: زاوية الفجر 18.5 درجة تحت الأفق، "
                "والعشاء بعد المغرب بتسعين دقيقة تصبح مئة وعشرين في رمضان. اليوم فجر %s الساعة %s "
                "وشروقها الساعة %s." % (n, (" (%s)" % where) if where else "", n, fajr, sunrise))

    def faq_block(n, t):
        d1 = "<details><summary>متى أذان الفجر في %s اليوم؟</summary><p>يؤذَّن للفجر في %s اليوم %s الساعة %s، وتشرق الشمس الساعة %s.</p></details>" % (n, n, greg, f12(t["Fajr"]), f12(t["Sunrise"]))
        d2 = "<details><summary>متى أذان المغرب في %s اليوم؟</summary><p>يؤذَّن للمغرب في %s اليوم الساعة %s، ويؤذَّن للعشاء الساعة %s.</p></details>" % (n, n, f12(t["Maghrib"]), f12(t["Isha"]))
        d3 = "<details><summary>كيف تُحسب مواقيت الصلاة في %s؟</summary><p>%s</p></details>" % (n, method_ans(n, t))
        return d1 + d2 + d3

    def stamp_asset_versions(path):
        """Rewrite the ?v= on our own stylesheets to a hash of their bytes.

    The literal in the head was a date, so it moved when nothing changed and stayed
    put when the CSS did - which is how a print stylesheet can ship and never reach a
    browser that already cached the old one.
    """
        s = open(path, encoding="utf-8").read()
        out = s
        for name in ("site.css", "pt-theme.css"):
            f = os.path.join(ROOT, "assets", name)
            if not os.path.exists(f):
                continue
            h = hashlib.sha256(open(f, "rb").read()).hexdigest()[:8]
            out = re.sub(r'/assets/%s\?v=[^"]*' % re.escape(name), '/assets/%s?v=%s' % (name, h), out)
        if out != s:
            open(path, "w", encoding="utf-8").write(out)


    def refresh_head(path, desc=None):
        s = open(path, encoding="utf-8").read()
        if desc:
            for pat in (r'(<meta name="description" content=")[^"]*(")',
                        r'(<meta property="og:description" content=")[^"]*(")',
                        r'(<meta name="twitter:description" content=")[^"]*(")'):
                s = re.sub(pat, lambda m: m.group(1) + desc + m.group(2), s)
            s = re.sub(r'("description":")[^"]*(",\s*"inLanguage")', lambda m: m.group(1) + desc + m.group(2), s, count=1)
        # tolerate a space after the colon: json.dumps writes '"dateModified": "..."' and the
        # old pattern only matched the hand-written unspaced form, so 207 pages kept a frozen
        # date while their content changed every day
        s = re.sub(r'"dateModified"\s*:\s*"\d{4}-\d{2}-\d{2}"', '"dateModified": "%s"' % iso, s)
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
                 '<div class="table-wrap"><table><caption>مواقيت الصلاة في %s بتاريخ %s حسب تقويم أم القرى</caption>'
                 '<thead><tr><th scope="col">الصلاة</th><th scope="col">الوقت</th></tr></thead><tbody>\n%s\n</tbody></table></div></section>\n'
                 % (c["name"], c["name"], greg, today_rows(slug)))
        month = ('<section id="month"><h2>مواقيت الصلاة في %s لشهر %s %d</h2><div class="table-wrap"><table>'
                 '<thead><tr><th scope="col">اليوم</th><th scope="col">الفجر</th><th scope="col">الشروق</th>'
                 '<th scope="col">الظهر</th><th scope="col">العصر</th><th scope="col">المغرب</th><th scope="col">العشاء</th></tr></thead><tbody>\n%s\n</tbody></table></div>'
                 '<p class="print-actions"><button type="button" class="print-btn" data-print="month">'
                 'طباعة جدول الشهر</button></p>'
                 '<script src="/assets/pt-print.js"></script></section>'
                 % (c["name"], ARM[TODAY.month-1], TODAY.year, month_rows(slug)))
        ok1 = swap(p, "DAILY", daily); ok2 = swap(p, "MONTH", month); ok3 = swap(p, "FAQ", faq_block(c["name"], DATA[slug]["t"]))
        if ok1 and ok2:
            changed += 1
            refresh_head(p, city_desc(c["name"], DATA[slug]["t"]))
            stamp_asset_versions(p)
            s = open(p, encoding="utf-8").read()
            s = re.sub(r'يؤذَّن للفجر في [^"<]*?ص، وتشرق الشمس الساعة [^"<]*?\.',
                       "يؤذَّن للفجر في %s اليوم %s الساعة %s، وتشرق الشمس الساعة %s." % (c["name"], greg, f12(DATA[slug]["t"]["Fajr"]), f12(DATA[slug]["t"]["Sunrise"])), s)
            s = re.sub(r'يؤذَّن للمغرب في [^"<]*?م، ويؤذَّن للعشاء الساعة [^"<]*?\.',
                       "يؤذَّن للمغرب في %s اليوم الساعة %s، ويؤذَّن للعشاء الساعة %s." % (c["name"], f12(DATA[slug]["t"]["Maghrib"]), f12(DATA[slug]["t"]["Isha"])), s)
            open(p, "w", encoding="utf-8").write(s)
    print("city pages updated:", changed)

    # about-city prose carries today's date, times and the Riyadh comparison: rebuild it,
    # and drop the duplicated section some pages got at generation time
    ABOUT_SENT = (r'يؤذَّن لصلاة الفجر في [^<]*?اليوم \d{1,2} \S+ \d{4} الساعة [^<]*?، وتشرق الشمس الساعة [^<]*?، '
                  r'ويؤذَّن لصلاة المغرب الساعة [^<]*?، فيبلغ طول النهار من الشروق إلى الغروب [^<]*?\. '
                  r'وبالنظر إلى موقعها الجغرافي، [^<]*?\.')

    def _ar(n, one, two, many, sing):
        # Arabic count agreement: 1, 2, 3-10, then the singular for 11 and above
        if n == 1: return one
        if n == 2: return two
        if 3 <= n <= 10: return "%d %s" % (n, many)
        return "%d %s" % (n, sing)

    def about_sentence(slug):
        c = META[slug]; n = c["name"]; t = DATA[slug]["t"]
        dh, dm = divmod(mins(t["Maghrib"]) - mins(t["Sunrise"]), 60)
        if dh and dm:
            day = "%s و%s" % (_ar(dh, "ساعة", "ساعتين", "ساعات", "ساعة"), _ar(dm, "دقيقة", "دقيقتين", "دقائق", "دقيقة"))
        elif dh:
            day = _ar(dh, "ساعة", "ساعتين", "ساعات", "ساعة")
        else:
            day = _ar(dm, "دقيقة", "دقيقتين", "دقائق", "دقيقة")
        diff = mins(t["Fajr"]) - mins(DATA["riyadh"]["t"]["Fajr"])
        if diff == 0:
            cmp_ = "يطابق أذان الفجر فيها أذان الرياض تقريبًا اليوم"
        elif diff > 0:
            cmp_ = "يتأخر أذان الفجر فيها عن أذان الرياض بنحو %s اليوم" % _ar(diff, "دقيقة واحدة", "دقيقتين", "دقائق", "دقيقة")
        else:
            cmp_ = "يسبق أذان الفجر فيها أذان الرياض بنحو %s اليوم" % _ar(-diff, "دقيقة واحدة", "دقيقتين", "دقائق", "دقيقة")
        return ("يؤذَّن لصلاة الفجر في %s اليوم %s الساعة %s، وتشرق الشمس الساعة %s، ويؤذَّن لصلاة المغرب الساعة %s، "
                "فيبلغ طول النهار من الشروق إلى الغروب %s. وبالنظر إلى موقعها الجغرافي، %s."
                % (n, greg, f12(t["Fajr"]), f12(t["Sunrise"]), f12(t["Maghrib"]), day, cmp_))

    about_fixed = 0
    for slug in META:
        p = os.path.join(ROOT, "prayer-times-%s.html" % slug)
        if not os.path.exists(p): continue
        s = open(p, encoding="utf-8").read(); orig = s
        seen = set()
        for m in reversed(list(re.finditer(r'<section id="about-city">.*?</section>', s, re.S))):
            if m.group(0) in seen:
                s = s[:m.start()] + s[m.end():]
            else:
                seen.add(m.group(0))
        s = re.sub(ABOUT_SENT, lambda m: about_sentence(slug), s)
        if s != orig:
            open(p, "w", encoding="utf-8").write(s); about_fixed += 1
    print("about-city prose refreshed:", about_fixed)

    # download block: only links to files that actually exist, refreshed on every run
    SITE = "https://prayertimessaudi.com"
    _DL = os.path.join(ROOT, "downloads")
    _TAG = "%04d-%02d" % (TODAY.year, TODAY.month)
    _MONTH_AR = ARM[TODAY.month - 1]
    dl_fixed = 0
    for slug in META:
        p = os.path.join(ROOT, "prayer-times-%s.html" % slug)
        if not os.path.exists(p):
            continue
        n = META[slug]["name"]
        items = []
        pdf = "prayer-times-%s-%s.pdf" % (_TAG, slug)
        if os.path.exists(os.path.join(_DL, pdf)):
            items.append('<li><a href="/downloads/%s" download>تحميل جدول %s لشهر %s PDF جاهز للطباعة</a></li>'
                         % (pdf, n, _MONTH_AR))
        ics = "prayer-times-%s.ics" % slug
        # the .ics download is added below, once, as the "just this once" option
        ims = "imsakiyat-ramadan-1448-%s-a4.pdf" % slug
        if os.path.exists(os.path.join(_DL, ims)):
            items.append('<li><a href="/downloads/%s" download>تحميل إمساكية رمضان 1448 في %s PDF</a></li>'
                         % (ims, n))
        if not items:
            continue
        # the sitewide path from a city page to the monthly calendar hub; it lives here, inside the
        # generator, so the nightly rebuild cannot drop it the way a hand-edited block would
        items.append('<li><a href="/monthly-prayer-times-pdf.html">تحميل تقويم الشهر PDF</a></li>')
        # Subscribe first, download second. A downloaded file is correct on the day it is saved
        # and wrong a month later; a subscription updates itself, which is the only version of
        # this page that keeps working after Google answers the query in its own box. The block
        # lives between the DOWNLOADS markers, so a second run replaces it instead of adding it.
        https_ics = "%s/downloads/prayer-times-%s.ics" % (SITE, slug)
        webcal_ics = "webcal://%s/downloads/prayer-times-%s.ics" % (SITE.replace("https://", ""), slug)
        items.insert(0, '<li><a href="/downloads/%s" download>تحميل مواقيت %s ملف تقويم (.ics) مرة واحدة</a></li>'
                     % (ics, n))
        html = ('<!--DOWNLOADS:START--><section id="downloads">'
                '<h2>مواقيت الصلاة في %s على تقويمك</h2>'
                '<p>اشترك مرة واحدة، والمواقيت تتحدّث في تقويمك لوحدها — مش محتاج تنزيل جديد كل شهر.</p>'
                '<p class="subscribe"><a class="btn btn-subscribe" href="%s">اشترك في تقويم %s</a></p>'
                '<h3>إزاي تشترك؟</h3><ul class="how">'
                '<li><strong>آيفون:</strong> افتح زر «اشترك» من سفاري، ولما يتفتح التقويم اختار «اشتراك».</li>'
                '<li><strong>أندرويد / تقويم جوجل:</strong> من «إضافة تقويم» اختار «من عنوان URL» '
                'والصق: <code dir="ltr">%s</code></li>'
                '<li><strong>مرة واحدة بس؟</strong> نزّل ملف .ics من اللينكات تحت وافتحه في تقويمك.</li>'
                '</ul><ul class="links">%s</ul></section><!--DOWNLOADS:END-->') % (
                    n, webcal_ics, n, https_ics, "".join(items))
        s = open(p, encoding="utf-8").read(); orig = s
        if "<!--DOWNLOADS:START-->" in s:
            s = re.sub(r"<!--DOWNLOADS:START-->.*?<!--DOWNLOADS:END-->", lambda m: html, s, flags=re.S)
        else:
            m = re.search(r'<section id="about-city">', s)
            if m:
                s = s[:m.start()] + html + s[m.start():]
        if s != orig:
            open(p, "w", encoding="utf-8").write(s); dl_fixed += 1
    print("download blocks:", dl_fixed)

    # city facts: qibla bearing, month extremes, minute differences vs the nearest cities.
    # Every number is computed from this city's own coordinates and the month's own times.
    _KA = (21.4225, 39.8262)
    _COMPASS = ["الشمال","شمال شمال شرق","الشمال الشرقي","شرق شمال شرق","الشرق","شرق جنوب شرق",
                "الجنوب الشرقي","جنوب جنوب شرق","الجنوب","جنوب جنوب غرب","الجنوب الغربي","غرب جنوب غرب",
                "الغرب","غرب شمال غرب","الشمال الغربي","شمال شمال غرب"]

    def _qibla(lat, lon):
        la1, lo1 = _rad(lat), _rad(lon)
        la2, lo2 = _rad(_KA[0]), _rad(_KA[1])
        dl = lo2 - lo1
        y = math.sin(dl)
        x = math.cos(la1) * math.tan(la2) - math.sin(la1) * math.cos(dl)
        b = (_deg(math.atan2(y, x)) + 360) % 360
        return b, _COMPASS[int((b + 11.25) % 360 // 22.5)]

    def _dist(a, b):
        la1, lo1, la2, lo2 = _rad(a[0]), _rad(a[1]), _rad(b[0]), _rad(b[1])
        h = math.sin((la2-la1)/2)**2 + math.cos(la1)*math.cos(la2)*math.sin((lo2-lo1)/2)**2
        return 2 * 6371 * math.asin(math.sqrt(h))

    def _hm(m):
        h, mi = divmod(int(m), 60)
        if h and mi:
            return "%s و%s" % (_ar(h, "ساعة", "ساعتين", "ساعات", "ساعة"), _ar(mi, "دقيقة", "دقيقتين", "دقائق", "دقيقة"))
        if h:
            return _ar(h, "ساعة", "ساعتين", "ساعات", "ساعة")
        return _ar(mi, "دقيقة", "دقيقتين", "دقائق", "دقيقة")

    def _compass_plain(b):
        """اتجاه القبلة بكلام يفهمه القارئ، لا باسم الدرجة الفلكي."""
        cards = [(0, "الشمال"), (90, "الشرق"), (180, "الجنوب"), (270, "الغرب")]
        b = b % 360
        for i, (ang, name) in enumerate(cards):
            diff = ((b - ang + 180) % 360) - 180
            if abs(diff) <= 45:
                if abs(diff) <= 8:
                    return "أي ناحية %s تقريبًا" % name
                tilt = cards[(i - 1) % 4][1] if diff < 0 else cards[(i + 1) % 4][1]
                return "أي ناحية %s، مايل ناحية %s شوية" % (name, tilt)
        return ""

    def _dur(total):
        return "%d:%02d" % (total // 60, total % 60)

    def year_block(slug):
        """جدول 12 شهرًا لأرقام المدينة نفسها: أبكر وأبطأ أذان في كل شهر، وأطول نهار.
    كل قيمة محسوبة من إحداثيات المدينة بطريقة أم القرى، ولا شيء منها منقول من موقع آخر."""
        import calendar as _cal
        c = META[slug]
        rows = []
        y, m = TODAY.year, TODAY.month
        for _ in range(12):
            fa, mg, dl = [], [], []
            for day in range(1, _cal.monthrange(y, m)[1] + 1):
                t = _times(y, m, day, c["lat"], c["lon"], 3)
                if t["fajr"] is None or t["maghrib"] is None or t["sunrise"] is None:
                    raise SystemExit("no times for %s %s-%s day %s" % (slug, y, m, day))
                f = int(round(t["fajr"] * 60)) % 1440
                g = int(round(t["maghrib"] * 60)) % 1440
                s = int(round(t["sunrise"] * 60)) % 1440
                fa.append(f); mg.append(g); dl.append(g - s)
            rows.append('<tr><th scope="row">%s %d</th>'
                        '<td data-l="الفجر أبكر">%s</td><td data-l="الفجر أبطأ">%s</td>'
                        '<td data-l="المغرب أبكر">%s</td><td data-l="المغرب أبطأ">%s</td>'
                        '<td data-l="أطول نهار">%s</td></tr>'
                        % (ARM[m - 1], y,
                           f12("%02d:%02d" % divmod(min(fa), 60)), f12("%02d:%02d" % divmod(max(fa), 60)),
                           f12("%02d:%02d" % divmod(min(mg), 60)), f12("%02d:%02d" % divmod(max(mg), 60)),
                           _dur(max(dl))))
            m += 1
            if m > 12:
                m, y = 1, y + 1
        return ('<h3>مواقيت %s على مدار 12 شهرًا</h3>'
                '<div class="table-wrap"><table><caption>أبكر وأبطأ أذان في كل شهر، وأطول نهار، محسوبة من إحداثيات %s على تقويم أم القرى</caption>'
                '<thead><tr><th scope="col">الشهر</th><th scope="col">الفجر أبكر</th><th scope="col">الفجر أبطأ</th>'
                '<th scope="col">المغرب أبكر</th><th scope="col">المغرب أبطأ</th><th scope="col">أطول نهار (ساعة:دقيقة)</th></tr></thead>'
                '<tbody>%s</tbody></table></div>'
                '<p class="month-note">الجدول يبدأ بالشهر الحالي ويمتد 12 شهرًا. كل قيمة فيه محسوبة من إحداثيات المدينة نفسها بطريقة أم القرى، '
                'و«أطول نهار» هو الفرق بين شروق الشمس والمغرب في أطول يوم بالشهر.</p>'
                ) % (c["name"], c["name"], "".join(rows))

    def review_block():
        return ('<p class="month-note">الأوقات محسوبة بطريقة أم القرى من إحداثيات المدينة نفسها، والطريقة مشروحة في '
                '<a href="/methodology.html">صفحة المنهجية</a>. المراجعة النهائية ومسؤولية النشر: '
                '<a href="/author.html">أحمد عاشور، مالك الموقع</a>. آخر تحديث للأوقات: %s. '
                '<a href="/about.html">عن الموقع</a>.</p>' % greg)

    def facts_block(slug):
        c = META[slug]; n = c["name"]; days = DATA[slug]["days"]
        rows = []
        for d in days:
            tm = d["timings"]
            rows.append((int(d["date"]["gregorian"]["day"]), {k: mins(tm[k][:5]) for k in KEYS}))
        def _ext(vals):
            lo = min(v for _, v in vals); hi = max(v for _, v in vals)
            return (lo, [x for x, v in vals if v == lo]), (hi, [x for x, v in vals if v == hi])

        def _span(days_):
            ds = sorted(days_)
            if len(ds) == 1:
                return "يوم %d %s" % (ds[0], ARM[TODAY.month-1])
            if ds == list(range(ds[0], ds[-1] + 1)):
                return "من %d إلى %d %s" % (ds[0], ds[-1], ARM[TODAY.month-1])
            return "في %s %s" % (" و".join(str(x) for x in ds), ARM[TODAY.month-1])

        dl = [(day, r["Maghrib"] - r["Sunrise"]) for day, r in rows]
        fa = [(day, r["Fajr"]) for day, r in rows]; mg = [(day, r["Maghrib"]) for day, r in rows]
        (dl_lo, dl_lo_days), (dl_hi, dl_hi_days) = _ext(dl)
        (fa_lo, fa_lo_days), (fa_hi, fa_hi_days) = _ext(fa)
        (mg_lo, mg_lo_days), (mg_hi, mg_hi_days) = _ext(mg)
        bearing, _compass = _qibla(c["lat"], c["lon"])
        # a neighbour is listed only when its name and coordinates have a documented source
        # (official Umm al-Qura city list, or two independent geocodes agreeing) and it is within 250 km
        _ok_tier = ("official", "verified")
        near = [(d, sl, m) for d, sl, m in sorted(
                    ((_dist((c["lat"], c["lon"]), (m["lat"], m["lon"])), sl, m) for sl, m in META.items()
                     if sl != slug and PROV.get(sl, {}).get("tier") in _ok_tier)) if d <= 250][:3]
        t = DATA[slug]["t"]
        nrows = []
        for dist, sl, m in near:
            mt = DATA[sl]["t"]
            df = mins(mt["Fajr"]) - mins(t["Fajr"]); dm = mins(mt["Maghrib"]) - mins(t["Maghrib"])
            def _w(x):
                if x == 0: return "نفس الدقيقة"
                return "%s %s" % ("مبكر بـ" if x < 0 else "متأخر بـ",
                                  _ar(abs(x), "دقيقة", "دقيقتين", "دقائق", "دقيقة"))
            _lnk = ('<a href="/prayer-times-%s.html">%s</a>' % (sl, m["name"])
                    if os.path.exists(os.path.join(ROOT, "prayer-times-%s.html" % sl)) else m["name"])
            nrows.append('<tr><th scope="row">%s</th><td data-l="الفجر">%s</td><td data-l="المغرب">%s</td></tr>' % (_lnk, _w(df), _w(dm)))
        if near:
            near_head = ("فرق المواقيت بين %s وأقرب المدن (اليوم %s)" % (n, greg) if near[0][0] <= 80
                         else "فرق المواقيت بين %s ومدن قريبة (اليوم %s)" % (n, greg))
            near_html = ('<h3>%s</h3>'
                         '<div class="table-wrap"><table><caption>الفروق بين كل مدينة و%s اليوم حسب تقويم أم القرى</caption>'
                         '<thead><tr><th scope="col">المدينة</th><th scope="col">الفجر</th>'
                         '<th scope="col">المغرب</th></tr></thead><tbody>%s</tbody></table></div>'
                         ) % (near_head, n, "".join(nrows))
        else:
            near_html = ''
        html = ('<!--FACTS:START--><section id="city-facts"><h2>حقائق مواقيت الصلاة في %s</h2>'
                '<ul class="facts">'
                '<li><strong>اتجاه القبلة:</strong> %s درجة من الشمال، %s.</li>'
                '<li><strong>طول النهار هذا الشهر:</strong> أطول نهار %s (%s)، وأقصره %s (%s).</li>'
                '<li><strong>الفجر:</strong> أبكر أذان %s الساعة %s، وآخره %s الساعة %s.</li>'
                '<li><strong>المغرب:</strong> أبكر أذان %s الساعة %s، وآخره %s الساعة %s.</li>'
                '</ul>%s'
                '<p class="month-note">أرقام %s محسوبة من إحداثياتها (%.4f شمالًا، %.4f شرقًا) على تقويم أم القرى، والفروق مع المدن المجاورة بتتغيّر شوية على مدار السنة.</p>'
                '</section><!--FACTS:END-->') % (
            n, ("%.1f" % bearing), _compass_plain(bearing),
            _span(dl_hi_days), _hm(dl_hi), _span(dl_lo_days), _hm(dl_lo),
            _span(fa_lo_days), f12("%02d:%02d" % divmod(fa_lo, 60)),
            _span(fa_hi_days), f12("%02d:%02d" % divmod(fa_hi, 60)),
            _span(mg_lo_days), f12("%02d:%02d" % divmod(mg_lo, 60)),
            _span(mg_hi_days), f12("%02d:%02d" % divmod(mg_hi, 60)),
            near_html, n, c["lat"], c["lon"])
        html = html.replace('</section><!--FACTS:END-->',
                            year_block(slug) + review_block() + '</section><!--FACTS:END-->')
        return html

    facts_fixed = 0
    for slug in META:
        p = os.path.join(ROOT, "prayer-times-%s.html" % slug)
        if not os.path.exists(p):
            continue
        s = open(p, encoding="utf-8").read(); orig = s
        html = facts_block(slug)
        if "<!--FACTS:START-->" in s:
            s = re.sub(r"<!--FACTS:START-->.*?<!--FACTS:END-->", lambda m: html, s, flags=re.S)
        else:
            m = re.search(r'<section id="mosques">', s) or re.search(r'<section id="about-city">', s)
            if m:
                s = s[:m.start()] + html + s[m.start():]
        if s != orig:
            open(p, "w", encoding="utf-8").write(s); facts_fixed += 1
    print("facts blocks:", facts_fixed)

    # homepage: hero Riyadh card, maghrib line, TOP table
    hp = os.path.join(ROOT, "index.html")
    s = open(hp, encoding="utf-8").read()
    hero = ('<section id="today" class="hero-card"><h2>اذان الرياض اليوم</h2><p id="next-prayer" class="next" aria-live="polite"></p>'
            '<div class="table-wrap"><table><caption>مواقيت الصلاة في الرياض بتاريخ %s حسب تقويم أم القرى</caption>'
            '<thead><tr><th scope="col">الصلاة</th><th scope="col">الوقت</th></tr></thead><tbody>\n%s\n</tbody></table></div></section>' % (greg, today_rows("riyadh")))
    s = re.sub(r'<section id="today" class="hero-card">.*?</section>', lambda m: hero, s, flags=re.S)
    mag_body = ('<p>يدخل وقت المغرب عند غروب الشمس. اليوم %s يؤذَّن للمغرب في الرياض الساعة %s، '
           'وفي جدة الساعة %s، وفي مكة المكرمة الساعة %s، وفي الدمام الساعة %s، حسب تقويم أم القرى.</p>'
           % (greg, f12(DATA["riyadh"]["t"]["Maghrib"]), f12(DATA["jeddah"]["t"]["Maghrib"]),
              f12(DATA["mecca"]["t"]["Maghrib"]), f12(DATA["dammam"]["t"]["Maghrib"])))
    m_mag = re.search(r'<section><h2>([أا]ذان المغرب اليوم في السعودية)</h2>.*?</section>', s, flags=re.S)
    if m_mag:
        mag = '<section><h2>%s</h2>%s</section>' % (m_mag.group(1), mag_body)
        s = re.sub(r'<section><h2>[أا]ذان المغرب اليوم في السعودية</h2>.*?</section>', lambda m: mag, s, flags=re.S)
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
                    r'(<meta name="twitter:description" content="[^"]*?)\d{1,2} \S+ \d{4}',
                    # JSON-LD WebPage description carries the same date as the meta tags;
                    # one "description": per region page, and [^"]*? keeps the match inside it
                    r'("description":"[^"]*?)\d{1,2} \S+ \d{4}'):
            s2 = re.sub(pat, lambda m: m.group(1) + greg, s2)
        s2 = re.sub(r'"dateModified"\s*:\s*"\d{4}-\d{2}-\d{2}"', '"dateModified": "%s"' % iso, s2)
        open(p, "w", encoding="utf-8").write(s2)

    # legacy redirect stub (jedah.html): keep its date line and dateModified current too
    jp = os.path.join(ROOT, "jedah.html")
    if os.path.exists(jp):
        retime_dates(jp)
        s = open(jp, encoding="utf-8").read()
        # tolerate a space after the colon: json.dumps writes '"dateModified": "..."' and the
        # old pattern only matched the hand-written unspaced form, so 207 pages kept a frozen
        # date while their content changed every day
        s = re.sub(r'"dateModified"\s*:\s*"\d{4}-\d{2}-\d{2}"', '"dateModified": "%s"' % iso, s)
        open(jp, "w", encoding="utf-8").write(s)


    # sitemap lastmod: only URLs whose page content actually changed in this run
    changed_files = set()
    for fn in _site_pages():
        h = hashlib.sha256(open(os.path.join(ROOT, fn), "rb").read()).hexdigest()
        if PRE.get(fn) != h:
            changed_files.add(fn)
    def _git_date(rel):
        """Last commit date (YYYY-MM-DD, Asia/Riyadh) for one page, or None when git cannot answer."""
        try:
            probe = subprocess.run(["git", "rev-parse", "--is-shallow-repository"], cwd=ROOT,
                                   capture_output=True, text=True, timeout=20)
            if probe.stdout.strip() == "true":
                return None  # shallow clone: every file would report the HEAD date
            out = subprocess.run(["git", "log", "-1", "--format=%ct", "--", rel], cwd=ROOT,
                                 capture_output=True, text=True, timeout=20).stdout.strip()
            if not re.fullmatch(r"[0-9]{9,11}", out):
                return None
            # %ct is a UTC epoch; the site's day is the Riyadh one, never the UTC one:
            # a commit made at 21:30Z is already the next day in Riyadh.
            return datetime.datetime.fromtimestamp(int(out), NOW.tzinfo).strftime("%Y-%m-%d")
        except Exception:
            return None
    def _page_modified(rel):
        """The page's own JSON-LD dateModified (YYYY-MM-DD), or None when it has none.

    The page is the source of truth for when its content last changed: the
    commit date also moves for metadata-only edits, which must not make the
    sitemap and the JSON-LD disagree.
    """
        try:
            with open(os.path.join(ROOT, rel), encoding="utf-8", errors="replace") as fh:
                m = re.search(r'"dateModified"\s*:\s*"([0-9]{4}-[0-9]{2}-[0-9]{2})"', fh.read())
            return m.group(1) if m else None
        except Exception:
            return None
    for sm in ("sitemap.xml", "articles.xml"):  # cities.xml has its own generator: build_cities_sitemap.py
        p = os.path.join(ROOT, sm)
        if not os.path.exists(p): continue
        s = open(p, encoding="utf-8").read()
        def stamp(m):
            block = m.group(0)
            loc = re.search(r"<loc>([^<]*)</loc>", block)
            if not loc: return block
            # URL -> path relative to the site root, so blog/*.html is matched too
            rel = loc.group(1).split("://", 1)[-1]
            rel = rel.split("/", 1)[1] if "/" in rel else ""
            if rel.endswith("/") or rel == "":
                rel = rel + "index.html"
            # a page that carries dateModified is the source of truth, so the
            # sitemap follows it even when it moves backwards (a correction, a revert)
            cur = re.search(r"<lastmod>([0-9]{4}-[0-9]{2}-[0-9]{2})</lastmod>", block)
            if not cur: return block
            want = _page_modified(rel)
            if want is None:
                # no dateModified: today for a page this run changed, else the page's
                # last commit date in Riyadh, and never backwards from what is there
                want = iso if rel in changed_files else _git_date(rel)
                if not want: return block
                want = max(want, cur.group(1))
            if cur.group(0) == "<lastmod>%s</lastmod>" % want: return block
            return block.replace(cur.group(0), "<lastmod>%s</lastmod>" % want)
        s = re.sub(r"<url>.*?</url>", stamp, s, flags=re.S)
        open(p, "w", encoding="utf-8").write(s)
    print("lastmod stamped for", len(changed_files), "changed pages")
    print("done", iso)


if __name__ == "__main__":
    main()
