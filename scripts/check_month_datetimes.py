# -*- coding: utf-8 -*-
"""Every month-table row must say the same thing twice.

Google reads <time datetime="...">; the visitor reads the text inside it. If they
disagree, the page is wrong for one of them, and nothing on the page says so.
This counts every row of every city page and fails on the first disagreement
instead of sampling a few.

    python3 scripts/check_month_datetimes.py                 # every city page
    python3 scripts/check_month_datetimes.py prayer-times-riyadh.html ...
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

MONTHS = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو",
          "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"]


def clock_minutes(text):
    """The 12-hour text back to minutes, the inverse of update_times.f12()."""
    m = re.match(r"^(\d{1,2}):(\d{2}) (ص|م)$", text.strip())
    if not m:
        return None
    h, mi, half = int(m.group(1)), int(m.group(2)), m.group(3)
    if h == 12:
        h24 = 0 if half == "ص" else 12
    else:
        h24 = h + 12 if half == "م" else h
    return h24 * 60 + mi


def check(path):
    s = open(path, encoding="utf-8").read()
    sec = re.search(r'<section id="month".*?</section>', s, re.S)
    if not sec:
        return None  # page carries no month table
    sec = sec.group(0)
    head = re.search(r"<h2>(.*?)</h2>", sec, re.S)
    h2 = head.group(1) if head else ""
    ym = re.search(r"(\d{4})", h2)
    year = ym.group(1) if ym else None
    month = next((i + 1 for i, n in enumerate(MONTHS) if n in h2), None)

    errors = []
    rows = re.findall(r"<tr[^>]*>(.*?)</tr>", sec, re.S)
    rows = [r for r in rows if "<time" in r]
    times = 0
    if not rows:
        # a table with no machine-readable row is the failure this file exists to
        # catch; counting zero rows and calling it OK is how a guard lies.
        return 0, 0, ["%s: the month table has no <time datetime> rows at all"
                      % os.path.basename(path)]
    for r in rows:
        d = re.search(r'<th scope="row"><time datetime="(\d{4})-(\d{2})-(\d{2})">([^<]*)</time>', r)
        if not d:
            errors.append("%s: a row's date cell has no <time datetime>" % os.path.basename(path))
            continue
        iso_y, iso_m, iso_d, label = d.group(1), d.group(2), d.group(3), d.group(4).strip()
        if not year or not month:
            errors.append("%s: cannot read the month from the section heading %r"
                          % (os.path.basename(path), h2))
            break
        if iso_y != year or int(iso_m) != month:
            errors.append("%s: row %r carries %s-%s but the table is %s %s"
                          % (os.path.basename(path), label, iso_y, iso_m, month, year))
        lm = re.match(r"^(\d{1,2})\s+(\S+)$", label)
        if not lm or int(lm.group(1)) != int(iso_d) or lm.group(2) != MONTHS[month - 1]:
            errors.append("%s: date text %r disagrees with datetime %s-%s-%s"
                          % (os.path.basename(path), label, iso_y, iso_m, iso_d))
        for m in re.finditer(r'<td><time datetime="(\d{2}):(\d{2})">([^<]*)</time></td>', r):
            times += 1
            want = int(m.group(1)) * 60 + int(m.group(2))
            got = clock_minutes(m.group(3))
            if got is None or got != want:
                errors.append("%s: %s cell says %r but datetime says %s:%s"
                              % (os.path.basename(path), label, m.group(3), m.group(1), m.group(2)))
    return len(rows), times, errors


def main():
    args = sys.argv[1:]
    if args:
        paths = args
    else:
        paths = sorted(glob.glob(os.path.join(ROOT, "prayer-times-*.html")))
    pages = rows = cells = 0
    errors = []
    for p in paths:
        if not os.path.isfile(p):
            errors.append("%s: no such file" % p)
            continue
        r = check(p)
        if r is None:
            continue
        n_rows, n_times, errs = r
        pages += 1
        rows += n_rows
        cells += n_times
        errors.extend(errs)
    print("%d pages, %d rows, %d time cells" % (pages, rows, cells))
    if errors:
        for e in errors[:20]:
            print("ERR:", e)
        print("MISMATCHES: %d" % len(errors))
        return 1
    print("OK: every row's datetime matches its visible text")
    return 0


if __name__ == "__main__":
    sys.exit(main())
