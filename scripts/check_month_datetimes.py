# -*- coding: utf-8 -*-
"""Every month-table row must say the same thing twice.

Google reads <time datetime="...">; the visitor reads the text inside it. If they
disagree the page is wrong for one of them, and nothing on the page says so.

Two lists decide what is measured, and neither of them is "zero rows means fine":

  scripts/month-table-pages.txt   pages that MUST carry a valid month table
  scripts/month-table-exempt.txt  pages that carry none, named one by one

A prayer-times-*.html page in neither list fails the run as unclassified, so a new
page cannot pass by simply having no table.

    python3 scripts/check_month_datetimes.py            # the lists, as the run does
    python3 scripts/check_month_datetimes.py a.html b.html   # named files (live check)
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MANIFEST = os.path.join(ROOT, "scripts", "month-table-pages.txt")
EXEMPT = os.path.join(ROOT, "scripts", "month-table-exempt.txt")

MONTHS = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو",
          "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"]


def read_list(path):
    if not os.path.exists(path):
        return None
    out = []
    for line in open(path, encoding="utf-8"):
        line = line.split("#", 1)[0].strip()
        if line:
            out.append(line)
    return out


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
    """(rows, cells, errors) for one page that must carry a table."""
    name = os.path.basename(path)
    if not os.path.isfile(path):
        return 0, 0, ["%s: listed in the manifest but the file does not exist" % name]
    s = open(path, encoding="utf-8").read()
    sec = re.search(r'<section id="month".*?</section>', s, re.S)
    if not sec:
        return 0, 0, ["%s: listed in the manifest but has no month table" % name]
    sec = sec.group(0)
    head = re.search(r"<h2>(.*?)</h2>", sec, re.S)
    h2 = head.group(1) if head else ""
    ym = re.search(r"(\d{4})", h2)
    year = ym.group(1) if ym else None
    month = next((i + 1 for i, n in enumerate(MONTHS) if n in h2), None)
    if not year or not month:
        return 0, 0, ["%s: cannot read the month and year from the table heading %r" % (name, h2)]

    errors = []
    rows = [r for r in re.findall(r"<tr[^>]*>(.*?)</tr>", sec, re.S) if "<time" in r]
    if not rows:
        # counting zero rows and calling it OK is how a guard lies about its work
        return 0, 0, ["%s: the month table has no <time datetime> rows at all" % name]

    cells = 0
    for r in rows:
        d = re.search(r'<th scope="row"><time datetime="(\d{4})-(\d{2})-(\d{2})">([^<]*)</time>', r)
        if not d:
            errors.append("%s: a row's date cell has no <time datetime>" % name)
            continue
        iso_y, iso_m, iso_d, label = d.group(1), d.group(2), d.group(3), d.group(4).strip()
        if iso_y != year or int(iso_m) != month:
            errors.append("%s: row %r carries %s-%s but the table is %02d %s"
                          % (name, label, iso_y, iso_m, month, year))
        lm = re.match(r"^(\d{1,2})\s+(\S+)$", label)
        if not lm or int(lm.group(1)) != int(iso_d) or lm.group(2) != MONTHS[month - 1]:
            errors.append("%s: date text %r disagrees with datetime %s-%s-%s"
                          % (name, label, iso_y, iso_m, iso_d))
        for m in re.finditer(r'<td><time datetime="(\d{2}):(\d{2})">([^<]*)</time></td>', r):
            cells += 1
            want = int(m.group(1)) * 60 + int(m.group(2))
            got = clock_minutes(m.group(3))
            if got is None or got != want:
                errors.append("%s: %s cell says %r but datetime says %s:%s"
                              % (name, label, m.group(3), m.group(1), m.group(2)))
    return len(rows), cells, errors


def main():
    args = sys.argv[1:]
    pages = rows = cells = 0
    errors = []

    if args:
        # live check: every named file must be a page that carries a table
        targets = args
        for p in targets:
            r = check(p)
            pages += 1
            rows += r[0]
            cells += r[1]
            errors.extend(r[2])
        exempt = 0
    else:
        manifest = read_list(MANIFEST)
        exempt_list = read_list(EXEMPT)
        if manifest is None or exempt_list is None:
            print("ERR: %s or %s is missing" % (MANIFEST, EXEMPT))
            return 1
        both = set(manifest) & set(exempt_list)
        if both:
            errors.append("listed as both with-table and no-table: %s" % ", ".join(sorted(both)))
        for name in manifest:
            r = check(os.path.join(ROOT, name))
            pages += 1
            rows += r[0]
            cells += r[1]
            errors.extend(r[2])
        known = set(manifest) | set(exempt_list)
        for p in sorted(glob.glob(os.path.join(ROOT, "prayer-times-*.html"))):
            n = os.path.basename(p)
            if n not in known:
                errors.append("%s: neither in month-table-pages.txt nor in month-table-exempt.txt"
                              % n)
        exempt = len(exempt_list)

    print("%d pages checked, %d rows, %d time cells, %d pages exempt by name"
          % (pages, rows, cells, exempt))
    if errors:
        for e in errors[:25]:
            print("ERR:", e)
        print("MISMATCHES: %d" % len(errors))
        return 1
    print("OK: every row's datetime matches its visible text")
    return 0


if __name__ == "__main__":
    sys.exit(main())
