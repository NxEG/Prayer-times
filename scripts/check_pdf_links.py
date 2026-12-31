#!/usr/bin/env python3
"""Report whether each city page's monthly PDF link points at a file that exists.

Report only: this script always exits 0. The workflow step that runs it carries
continue-on-error until it has been green on a real run.

The order it protects: the month's PDFs are built before the pages that link them.
If that order slips, a page links a PDF that is not in the repo yet, and the site
ships a 404 behind a download button. The reverse also counts: a PDF built for the
month that no page links is a file nobody can reach.
"""
from __future__ import annotations

import datetime
import json
import pathlib
import re
import sys
from zoneinfo import ZoneInfo

ROOT = pathlib.Path(__file__).resolve().parent.parent
META = ROOT / "scripts" / "cities-meta.json"
DOWNLOADS = ROOT / "downloads"
HREF = re.compile(r'href="/downloads/(prayer-times-(\d{4}-\d{2})-[a-z0-9-]+\.pdf)"')


def main() -> int:
    month = datetime.datetime.now(ZoneInfo("Asia/Riyadh")).strftime("%Y-%m")
    slugs = list(json.loads(META.read_text(encoding="utf-8")).keys())
    ok = broken = orphan = neither = 0
    problems: list[str] = []

    for slug in slugs:
        page = ROOT / f"prayer-times-{slug}.html"
        name = f"prayer-times-{month}-{slug}.pdf"
        has_link = False
        if page.is_file():
            hrefs = {m.group(1) for m in HREF.finditer(page.read_text(encoding="utf-8"))}
            has_link = name in hrefs
        has_file = (DOWNLOADS / name).is_file()
        if has_link and has_file:
            ok += 1
        elif has_link:
            broken += 1
            problems.append(f"BROKEN LINK   {page.name} -> downloads/{name} (no such file)")
        elif has_file:
            orphan += 1
            problems.append(f"ORPHAN PDF    downloads/{name} (no link on {page.name})")
        else:
            neither += 1
            problems.append(f"NO LINK, NO FILE  {page.name} / downloads/{name}")

    built = len(list(DOWNLOADS.glob(f"prayer-times-{month}-*.pdf")))
    total = ok + broken + orphan + neither
    print(f"month {month} (Asia/Riyadh), cities {len(slugs)}")
    print(f"pages checked {total} = {ok} ok + {broken} broken link + {orphan} orphan pdf + {neither} no link, no file")
    print(f"pdfs for {month} in downloads: {built}")
    for line in problems:
        print(line)
    if total != len(slugs):
        print(f"ARITHMETIC MISMATCH: counted {total} pages for {len(slugs)} cities")
    verdict = "clean" if broken == 0 and orphan == 0 and neither == 0 else "not clean"
    print(f"report only, this step never fails the job: {verdict}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
