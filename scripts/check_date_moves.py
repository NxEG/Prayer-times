#!/usr/bin/env python3
"""A date may only move when the reader sees something different.

dateModified says when the page last changed. On 28 Dec 2026 five pages moved to that day
while their visible text was character-for-character what it was the day before; the only
change was the date inside the JSON-LD. A crawler reads that as freshness that does not
exist.

The push gate in tools/pray_push.sh covers the other direction - a visible change must carry
today's date. This is the same rule read backwards: a moved date must carry a visible change.
Both halves are needed, or a page can claim freshness it never earned.

Run: python3 scripts/check_date_moves.py [--base origin/main] [--root .]

Known limit, written down so nobody re-opens it as a fresh bug: a page that changed and then
went back to what it showed before keeps the date of the later change. adua-mayyit lost an
in-link on 27 Dec and got it back on 28 Dec; the reader saw the same text both days, and the
date says 28. Catching that needs the round trip judged at the commit that moved the date
against one specific earlier state, and a first attempt at it flagged 91 legitimate daily
pages (prayer-times-abha really did change: «أحد 27 ديسمبر» -> «اثنين 28 ديسمبر»). Left open
on purpose rather than shipped as a rule that fails on clean pages.

Proven on 28 Dec 2026: moving one page's dateModified to 2026-12-29 with its text untouched
made it exit 1 and name the page; restoring the date made it exit 0 over 219 pages.
"""
import argparse
import re
import subprocess
import sys
import os

DM = re.compile(r'"dateModified"\s*:\s*"(\d{4}-\d{2}-\d{2})"')


def visible(html):
    """What a reader sees: no scripts, no styles, no tags, no runs of whitespace."""
    html = re.sub(r'<script.*?</script>|<style.*?</style>', ' ', html, flags=re.S)
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', html)).strip()


def at(rev, path):
    r = subprocess.run(['git', 'show', '%s:%s' % (rev, path)], capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--base', default='origin/main')
    ap.add_argument('--root', default='.')
    a = ap.parse_args()
    root = os.path.abspath(a.root)
    moved, checked = [], 0
    for base, _, files in os.walk(root):
        if '/.git' in base:
            continue
        for fn in files:
            if not fn.endswith('.html'):
                continue
            p = os.path.join(base, fn)
            rel = os.path.relpath(p, root)
            old = at(a.base, rel)
            if old is None:
                continue
            new = open(p, encoding='utf-8').read()
            om, nm = DM.search(old), DM.search(new)
            if not om or not nm:
                continue
            checked += 1
            if om.group(1) != nm.group(1) and visible(old) == visible(new):
                moved.append((rel, om.group(1), nm.group(1)))
    if moved:
        print('FAIL: %d page(s) moved dateModified without a visible change' % len(moved))
        for rel, o, n in moved[:8]:
            print('  %s: %s -> %s, text identical' % (rel, o, n))
        print('A date is a claim about the page, not about the build.')
        return 1
    print('date moves ok: %d page(s) compared against %s, every moved date has a visible change'
          % (checked, a.base))
    return 0


if __name__ == '__main__':
    sys.exit(main())
