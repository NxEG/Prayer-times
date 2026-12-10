#!/usr/bin/env python3
"""Rolling 30-day prayer-time calendar (.ics) for every city.

Run: python3 scripts/build_ics.py
One VEVENT per prayer per day, all-day-free timed events in Asia/Riyadh.
The window starts today and runs 30 days, so a monthly rerun keeps it fresh.
"""
import datetime
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_src = open(os.path.join(ROOT, "scripts", "update_times.py"), encoding="utf-8").read()
_cut = _src.index("PRE = {")
_ns = {"__file__": os.path.join(ROOT, "scripts", "update_times.py"), "__name__": "m"}
exec(compile(_src[:_cut], "update_times.py", "exec"), _ns)
META = _ns["META"]
_times = _ns["_times"]
_hm = _ns["_hm"]

SITE = "https://prayertimessaudi.com"
START = datetime.date.today()
DAYS = 30
STAMP = datetime.datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
NAMES = [("fajr", "الفجر"), ("dhuhr", "الظهر"), ("asr", "العصر"),
         ("maghrib", "المغرب"), ("isha", "العشاء")]


def fold(line, limit=73):
    """RFC 5545 line folding on character boundaries."""
    out, cur = [], ""
    for ch in line:
        if len((cur + ch).encode("utf-8")) > limit:
            out.append(cur)
            cur = " " + ch
        else:
            cur += ch
    out.append(cur)
    return "\r\n".join(out)


def ics_time(d, hhmm):
    h, m = int(hhmm[:2]), int(hhmm[3:])
    return f"{d:%Y%m%d}T{h:02d}{m:02d}00"


def build(slug):
    c = META[slug]
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//prayertimessaudi.com//prayer times//AR",
             "CALSCALE:GREGORIAN", "METHOD:PUBLISH", f"X-WR-CALNAME:مواقيت الصلاة — {c['name']}",
             "X-WR-TIMEZONE:Asia/Riyadh",
             "BEGIN:VTIMEZONE", "TZID:Asia/Riyadh", "BEGIN:STANDARD", "DTSTART:19700101T000000",
             "TZOFFSETFROM:+0300", "TZOFFSETTO:+0300", "TZNAME:+03", "END:STANDARD", "END:VTIMEZONE"]
    for i in range(DAYS):
        d = START + datetime.timedelta(days=i)
        t = _times(d.year, d.month, d.day, c["lat"], c["lon"], 3)
        times = {"fajr": _hm(t["fajr"]), "dhuhr": _hm(t["dhuhr"]), "asr": _hm(t["asr"]),
                 "maghrib": _hm(t["maghrib"]), "isha": _hm(t["maghrib"], 90)}
        for key, label in NAMES:
            start = ics_time(d, times[key])
            end = ics_time(d, _hm(t["maghrib"] if key == "isha" else t[key], 90 + 15 if key == "isha" else 15))
            lines += ["BEGIN:VEVENT",
                      f"UID:{d:%Y%m%d}-{key}-{slug}@prayertimessaudi.com",
                      f"DTSTAMP:{STAMP}",
                      f"DTSTART;TZID=Asia/Riyadh:{start}",
                      f"DTEND;TZID=Asia/Riyadh:{end}",
                      f"SUMMARY:{label} — {c['name']}",
                      f"LOCATION:{c['name']}, السعودية",
                      f"DESCRIPTION:مواقيت أم القرى — {SITE}/prayer-times-{slug}.html",
                      "TRANSP:TRANSPARENT", "END:VEVENT"]
    lines.append("END:VCALENDAR")
    return "\r\n".join(fold(x) for x in lines) + "\r\n"


def main():
    dl = os.path.join(ROOT, "downloads")
    os.makedirs(dl, exist_ok=True)
    n = 0
    for slug in META:
        with open(os.path.join(dl, f"prayer-times-{slug}.ics"), "w", encoding="utf-8", newline="") as fh:
            fh.write(build(slug))
        n += 1
    print("ics files", n)


if __name__ == "__main__":
    main()
