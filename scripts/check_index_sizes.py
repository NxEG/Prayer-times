#!/usr/bin/env python3
"""Every size the download index prints must equal the bytes of the file it links to.

blog/adhkar-pdf-download.html prints, for each PDF, a size cell ("129 ك.ب"), and the
page states a file count and a total in the lead and in the FAQ. On 26 Dec 2026
fourteen of forty-one cells were lower than the file they point at (eleven by 2 KiB,
three by 4-16 KiB) while the commit that rewrote the page said the numbers were
"measured from the files the page links to, not typed". The count had been measured;
the size had been typed.

So: os.path.getsize() on the file the row links to decides, never the page's own claim.
A missing file, a wrong count, a wrong total, or a linked page whose own badge
disagrees with the same file by more than 2% all fail.

Read the row, never the first number after a link. Each row prints link, then title,
then size, so a scan that takes the first "\\d+ ك.ب" after an href reports the size of the
row BELOW it. A quick grep on this page produced twelve false mismatches that way on
26 Dec 2026, minutes after the real ones were fixed; the row regex below is the fix.
"""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
from sizes import kb  # one rounding rule, shared with the page builder
import glob
import re
import sys

INDEX = "blog/adhkar-pdf-download.html"
ROW = re.compile(
    r'<tr><td><a href="(?P<page>/blog/[^"]+\.html)">(?P<name>.*?)</a></td>'
    r'<td class="sz">(?P<size>[^<]*)</td>'
    r'<td><a href="(?P<pdf>/blog/files/[^"]+\.pdf)"'
)
COUNT = re.compile(r"(\d+)\s*ملفًا")
TOTAL = re.compile(r"بإجمالي\s*([\d.]+)\s*ميجابايت")
BADGE = re.compile(r"نحو\s*(\d+)\s*كيلوبايت")
KIB = 1024
BADGE_TOLERANCE = 0.02


def main():
    try:
        html = open(INDEX, encoding="utf-8").read()
    except OSError as e:
        print(f"FAIL: cannot read {INDEX}: {e}")
        return 1

    rows = [m.groupdict() for m in ROW.finditer(html)]
    if not rows:
        print(f"FAIL: {INDEX}: no download rows matched; the table markup changed")
        return 1

    fails = []
    total = 0
    for r in rows:
        path = r["pdf"].lstrip("/")
        claim = re.search(r"\d+", r["size"])
        if claim is None:
            fails.append(f"{r['pdf']}: size cell {r['size']!r} carries no number")
            continue
        claimed_kib = int(claim.group(0))
        if not os.path.exists(path):
            fails.append(f"{r['pdf']}: linked file does not exist on disk")
            continue
        real = os.path.getsize(path)
        total += real
        real_kib = kb(real)
        if abs(claimed_kib - real_kib) > 0:
            fails.append(
                f"{r['pdf']}: index says {claimed_kib} ك.ب, file is {real} bytes "
                f"({real_kib} KiB) — off by {abs(claimed_kib - real_kib)} KiB"
            )
        page_path = r["page"].lstrip("/")
        if os.path.exists(page_path):
            page = open(page_path, encoding="utf-8").read()
            badge = BADGE.search(page)
            if badge:
                claimed = int(badge.group(1))
                if abs(claimed - real_kib) > BADGE_TOLERANCE * real_kib:
                    fails.append(
                        f"{r['page']}: badge says نحو {claimed} كيلوبايت, "
                        f"{path} is {real} bytes ({real_kib} KiB)"
                    )

    # الاتجاهان: كل ملف على القرص له صف، وكل صف له ملف.
    # الحارس كان بيعدّ الصفوف ويقول "تمام" وفيه 3 ملفات منشورة مش في الصفحة.
    listed = {r["pdf"].lstrip("/") for r in rows}
    on_disk = set(glob.glob("blog/files/*.pdf"))
    for missing_row in sorted(on_disk - listed):
        fails.append(f"{missing_row}: the file is published but no row lists it")
    for broken in sorted(listed - on_disk):
        fails.append(f"{broken}: a row links to it but the file does not exist")

    counts = {int(c) for c in COUNT.findall(html)}
    if not counts:
        fails.append("the page states no file count")
    elif counts != {len(rows)}:
        fails.append(f"the page states {sorted(counts)} files but the table has {len(rows)} rows")

    totals = [float(t) for t in TOTAL.findall(html)]
    real_mib = total / (KIB * KIB)
    if not totals:
        fails.append("the page states no total size")
    for t in totals:
        if abs(t - real_mib) > 0.05:
            fails.append(f"the page states {t} ميجابايت but the {len(rows)} files are {real_mib:.2f} MiB")

    for f in fails:
        print("FAIL: " + f)
    if fails:
        return 1
    print(f"index sizes ok: {len(rows)} files, {total} bytes = {real_mib:.2f} MiB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
