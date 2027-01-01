#!/usr/bin/env python3
"""Prayer-time calendar (.ics) for every city.

Run: python3 scripts/build_ics.py
One VEVENT per prayer per day, timed events in Asia/Riyadh.
The window runs from today to the end of NEXT month. A file is rewritten only when
it holds fewer than KEEP_DAYS (25) days of future entries, so a subscriber's calendar
never runs out and the 72 files are not rewritten every night.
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


RIYADH = datetime.timezone(datetime.timedelta(hours=3))

# days since a fixed epoch: increases with every build, identical for two builds in one day
SEQ = (datetime.datetime.now(datetime.timezone.utc).date()
       - datetime.date(2026, 1, 1)).days


def _today():
    """Today in Asia/Riyadh, never the runner's UTC date.

    GitHub's runner is UTC, so between 21:00 and 24:00 UTC it is already the next
    day in Riyadh; date.today() there built yesterday's pages while the sitemap
    stamp wrote Riyadh's date. BUILD_TODAY still overrides for tests.
    """
    v = os.environ.get("BUILD_TODAY")
    return datetime.date.fromisoformat(v) if v else datetime.datetime.now(RIYADH).date()


def _end_of_next_month(d):
    y, m = (d.year + 1, 1) if d.month == 12 else (d.year, d.month + 1)
    ny, nm = (y + 1, 1) if m == 12 else (y, m + 1)
    return datetime.date(ny, nm, 1) - datetime.timedelta(days=1)


START = _today()
END = _end_of_next_month(START)
DAYS = (END - START).days + 1
# DTSTAMP is the edition's own day, not the build's clock: two builds of the same edition
# must produce the same bytes, or every nightly run rewrites 73 calendars that did not
# change. SEQUENCE still moves per edition, which is what a subscriber's client reads.
STAMP = datetime.datetime.combine(START, datetime.time(0, 0), tzinfo=datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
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
                      # A rewritten file must move the events a subscriber already has, and
                      # a calendar client only replaces an event when SEQUENCE goes up. Without
                      # it a corrected time sat next to the old one or was ignored. One value
                      # per build day: the same day's rebuild is idempotent, and every later
                      # rebuild is higher.
                      f"SEQUENCE:{SEQ}",
                      f"DTSTAMP:{STAMP}",
                      f"DTSTART;TZID=Asia/Riyadh:{start}",
                      f"DTEND;TZID=Asia/Riyadh:{end}",
                      f"SUMMARY:{label} — {c['name']}",
                      f"LOCATION:{c['name']}, السعودية",
                      f"DESCRIPTION:مواقيت أم القرى — {SITE}/prayer-times-{slug}.html",
                      "TRANSP:TRANSPARENT", "END:VEVENT"]
    lines.append("END:VCALENDAR")
    return "\r\n".join(fold(x) for x in lines) + "\r\n"


KEEP_DAYS = 25


def days_left(path, today):
    """How many days of future entries an existing .ics still holds, or None."""
    try:
        raw = open(path, encoding="utf-8").read()
    except OSError:
        return None
    days = [datetime.date(int(m[0:4]), int(m[4:6]), int(m[6:8]))
            for m in re.findall(r"^DTSTART;TZID=Asia/Riyadh:(\d{8})T", raw, re.M)]
    return (max(days) - today).days if days else None


def main():
    dl = os.path.join(ROOT, "downloads")
    os.makedirs(dl, exist_ok=True)
    n = skipped = 0
    for slug in META:
        path = os.path.join(dl, f"prayer-times-{slug}.ics")
        left = days_left(path, START)
        # a file with enough days left is current, unless it was built by code that did not
        # write SEQUENCE: on 24 Dec 2026 every live calendar sat 17 days into a 52-day window,
        # so the "enough days left" rule skipped all 73 and the SEQUENCE fix would have waited
        # until 6 Jan. A file that cannot update a subscriber is not current.
        has_seq = False
        try:
            with open(path, encoding="utf-8", newline="") as fh:
                has_seq = "\r\nSEQUENCE:" in fh.read()
        except OSError:
            pass
        if left is not None and left >= KEEP_DAYS and has_seq:
            skipped += 1
            continue
        with open(path, "w", encoding="utf-8", newline="") as fh:
            fh.write(build(slug))
        n += 1
    print(f"ics written {n} skipped {skipped} window {START}..{END} ({DAYS} days), "
          f"rewritten only when a file has fewer than {KEEP_DAYS} days left")


if __name__ == "__main__":
    main()
