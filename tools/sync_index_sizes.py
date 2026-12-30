#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The download index prints each PDF's size from the file itself, not from a stored number.

Why this exists: on 30 Dec 2026 five index numbers were stale — adua-mayyit.pdf printed
88 ك.ب for a 96,560-byte file, dua-suq.pdf printed 64 for 68,070, and the page's total said
4.7 ميجابايت for 54 files totalling 4.75 MiB. The sizes were typed when the rows were added
and never followed the files after they were rebuilt. The checker caught it; nothing had
written it.

So the index is written here, from os.path.getsize on the file each row links to, with one
rounding rule (tools/sizes.kb) for the rows and 1024 for the total. Run it after any rebuild:

  python3 tools/sync_index_sizes.py            # rewrite the page
  python3 tools/sync_index_sizes.py --check    # exit 1 if anything is stale
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sizes import kb

INDEX = "blog/adhkar-pdf-download.html"
ROW = re.compile(
    r'(<tr><td><a href="(?P<page>/blog/[^"]+\.html)">(?P<name>.*?)</a></td>'
    r'<td class="sz">)(?P<size>[^<]*)(</td>'
    r'<td><a href="(?P<pdf>/blog/files/[^"]+\.pdf)")'
)
COUNT = re.compile(r"(\d+)(\s*ملفًا)")
TOTAL = re.compile(r"(بإجمالي\s*)([\d.]+)(\s*ميجابايت)")
KIB = 1024


def main():
    check = "--check" in sys.argv
    html = open(INDEX, encoding="utf-8").read()
    rows = list(ROW.finditer(html))
    if not rows:
        print("FAIL: %s: no download rows matched; the table markup changed" % INDEX)
        return 1

    out, last, total, stale = [], 0, 0, []
    for m in rows:
        path = m.group("pdf").lstrip("/")
        if not os.path.exists(path):
            print("FAIL: %s: the row links to a file that does not exist" % path)
            return 1
        real = os.path.getsize(path)
        total += real
        want = "%d ك.ب" % kb(real)
        if m.group("size").strip() != want:
            stale.append("%s: %r -> %r" % (path, m.group("size").strip(), want))
        out.append(html[last:m.start("size")])
        out.append(want)
        last = m.end("size")
    out.append(html[last:])
    html = "".join(out)

    n = len(rows)
    mib = total / (KIB * KIB)
    html, c = COUNT.subn(lambda m: "%d%s" % (n, m.group(2)), html)
    html, t = TOTAL.subn(lambda m: "%s%.2f%s" % (m.group(1), mib, m.group(3)), html)

    if check:
        if stale:
            for s in stale:
                print("STALE " + s)
        if c == 0 or t == 0:
            print("FAIL: the page states no file count or no total size")
        if stale or c == 0 or t == 0:
            return 1
        print("index sizes ok: %d rows, %d bytes = %.2f MiB" % (n, total, mib))
        return 0

    open(INDEX, "w", encoding="utf-8").write(html)
    print("index sizes written: %d rows, %d bytes = %.2f MiB, %d cell(s) corrected"
          % (n, total, mib, len(stale)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
