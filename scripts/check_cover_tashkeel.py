#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A cover line that quotes scripture must carry its tashkeel, because the cover says so.

Why this exists: every sheet carries the line «النص عربي مشكول» on its download page. On
30 Dec 2026 the reviewer found the cover of adua-quran printing «وما كان قولهم (آل عمران
147)» — a Qur'anic verse with no vowel marks at all, under a line that promises them. The
body of the page was vocalised; the cover was not, and nothing measured the cover.

The rule, and how a line is judged:
  * a line is a QUOTE when, with the diacritics and the punctuation removed, it is a prefix of
    one of the unit's own item texts. Those are the verses, the du'as and the hadiths the
    sheet carries;
  * a quote must contain diacritics in the built cover;
  * a line that is not a quote is a label («آية الكرسي»، «خاتمة البقرة 286») and is allowed
    bare — the exception is the line's own identity, not a list someone maintains.

It reads the cover data the builder hands to the PDF (tools/work/<slug>-pdf.json), which is
the text drawn on the page verbatim, and it runs on what the last build produced.

  python3 scripts/check_cover_tashkeel.py            # every built cover
  python3 scripts/check_cover_tashkeel.py --list     # just the offending lines
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = os.path.join(ROOT, "tools", "work")
DIAC = re.compile(r"[\u064b-\u0652\u0670\u06d6-\u06ed]")
ARABIC = re.compile(r"[\u0621-\u064a]")
STRIP = re.compile(r"[^\u0621-\u064a]+")


def norm(t):
    """Letters only: diacritics, punctuation and spacing all removed."""
    t = DIAC.sub("", t)
    return STRIP.sub("", t)


def classify(line, items):
    """('quote', item_text) when the line is the opening of one of the unit's texts."""
    n = norm(line)
    if len(n) < 6:
        return None
    for text in items:
        if norm(text).startswith(n):
            return text
    return None


def units():
    out = []
    for f in sorted(glob.glob(os.path.join(WORK, "*-pdf.json"))):
        d = json.load(open(f, encoding="utf-8"))
        out.append((d.get("slug") or os.path.basename(f)[:-8], d))
    return out


def main():
    show = "--list" in sys.argv
    bad, checked, quotes = [], 0, 0
    for slug, d in units():
        items = [i.get("text", "") for i in d.get("items", [])]
        for line in d.get("cover_list", []):
            checked += 1
            if not ARABIC.search(line):
                continue
            src = classify(line, items)
            if not src:
                continue                      # a label, not a quotation
            quotes += 1
            if not DIAC.search(line):
                bad.append((slug, line, src))
    if show:
        for slug, line, src in bad:
            print("%-28s %s\n%28s (from) %s" % (slug, line, "", src[:90]))
    print("cover lines checked: %d | quotations: %d | quotations without tashkeel: %d"
          % (checked, quotes, len(bad)))
    if bad and not show:
        for slug, line, _ in bad[:12]:
            print("FAIL %s: %s" % (slug, line))
        if len(bad) > 12:
            print("... and %d more (run with --list)" % (len(bad) - 12))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
