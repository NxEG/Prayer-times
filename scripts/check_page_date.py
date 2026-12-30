#!/usr/bin/env python3
"""The page a visitor lands on must carry today's date in Riyadh, not yesterday's.

Every other guard here compares the site with itself: the sitemap against the pages, the
month-table text against its own datetime, a citation against its source. None of them can
see that the whole build ran a day behind. That is what a late cron does, and it is the one
failure this nightly exists to prevent: the JS swap makes the page look right in a browser
that runs scripts, while Google and a reader without JS get yesterday's date over today's
times.

So the nightly runs this after the build and before the commit: a page whose date is not
today is never pushed. It prints both dates, because "wrong" on its own sends someone to the
build log when the answer is on the page.

    python3 scripts/check_page_date.py                         # index.html, today in Riyadh
    python3 scripts/check_page_date.py index.html 2026-12-31    # a named page, a named day
"""
import datetime
import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# The date line the build writes: <p class="date-line">الخميس <time datetime="…">…
# Preferring it means a page that puts a time cell first is still read by its date line;
# the bare fallback keeps a page whose date line was reworded from passing as undated.
DATE_LINE = re.compile(r'<p class="date-line">.*?<time[^>]*\bdatetime="(\d{4}-\d{2}-\d{2})"', re.S)
ANY_DATE = re.compile(r'<time[^>]*\bdatetime="(\d{4}-\d{2}-\d{2})"')


def riyadh_today():
    try:
        from zoneinfo import ZoneInfo
        return datetime.datetime.now(ZoneInfo("Asia/Riyadh")).strftime("%Y-%m-%d")
    except Exception:
        # Saudi Arabia has never used daylight saving; +03 is the whole rule.
        return datetime.datetime.now(
            datetime.timezone(datetime.timedelta(hours=3))).strftime("%Y-%m-%d")


def page_date(html):
    m = DATE_LINE.search(html) or ANY_DATE.search(html)
    return m.group(1) if m else None


def main(argv):
    path = argv[0] if argv else "index.html"
    expected = argv[1] if len(argv) > 1 else riyadh_today()
    full = path if os.path.isabs(path) else os.path.join(REPO, path)
    if not os.path.exists(full):
        print("FAIL %s: no such page" % path)
        return 1
    found = page_date(open(full, encoding="utf-8").read())
    if found is None:
        print("FAIL %s: no dated <time> element, so the page never says which day it is for" % path)
        return 1
    if found != expected:
        print("FAIL %s carries %s but today in Riyadh is %s" % (path, found, expected))
        return 1
    print("OK: %s carries %s, today in Riyadh" % (path, found))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
