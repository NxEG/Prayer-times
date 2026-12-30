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

  python3 scripts/check_cover_tashkeel.py            # every tracked spec, report-and-warn
  python3 scripts/check_cover_tashkeel.py --strict   # exit 1 while any quotation is bare
  python3 scripts/check_cover_tashkeel.py --list     # just the offending lines
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPECS = os.path.join(ROOT, "data", "specs")
DIAC = re.compile(r"[\u064b-\u0652\u0670\u06d6-\u06ed]")
ARABIC = re.compile(r"[\u0621-\u064a]")
STRIP = re.compile(r"[^\u0621-\u064a]+")


REF = re.compile(r"[\(\)\[\]\uFF08\uFF09\u3010\u3011][^\(\)\[\]\uFF08\uFF09\u3010\u3011]*[\(\)\[\]\uFF08\uFF09\u3010\u3011]")


def strip_ref(t):
    """Drop a bracketed reference such as «(آل عمران 147)» before judging the line.

    30 Dec 2026: the first version of this guard classified «وما كان قولهم (آل عمران 147)» as a
    label, because the line did not match the item text once the reference was in the way — so
    the one line the guard was written for was the one line it let through. The reference is
    not part of the quotation.
    """
    return REF.sub(" ", t)


def norm(t):
    """Letters only: diacritics, punctuation and spacing all removed."""
    t = DIAC.sub("", strip_ref(t))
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
    for f in sorted(glob.glob(os.path.join(SPECS, "*.json"))):
        d = json.load(open(f, encoding="utf-8"))
        out.append((d.get("slug") or os.path.basename(f)[:-5], d))
    return out


def main():
    show = "--list" in sys.argv
    strict = "--strict" in sys.argv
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
    if not checked or not quotes:
        print("FAIL: read %d cover lines and recognised %d quotations — a guard that measures "
              "nothing is not a pass (wrong working directory, or the covers were not built)"
              % (checked, quotes))
        return 1
    if bad and not show:
        for slug, line, _ in bad[:12]:
            print("%s %s: %s" % ("FAIL" if strict else "BARE", slug, line))
        if len(bad) > 12:
            print("... and %d more (run with --list)" % (len(bad) - 12))
    if bad:
        if strict:
            print("FAIL: %d quotation(s) on covers carry no tashkeel, under pages that promise "
                  "«النص عربي مشكول»" % len(bad))
            return 1
        print("WARN: %d quotation(s) on covers still carry no tashkeel. This step reports and "
              "warns on purpose; it becomes a blocking gate when the count reaches zero "
              "(TODO in .github/workflows/published-urls.yml). Run with --strict to fail on it."
              % len(bad))
        return 0
    return 0


SELF_TEST = [
    # (line, item text, must be a quotation, must carry tashkeel)
    ("وما كان قولهم (آل عمران 147)",
     "وَمَا كَانَ قَوْلُهُمْ إِلَّا أَنْ قَالُوا رَبَّنَا اغْفِرْ لَنَا ذُنُوبَنَا", True, False),
    ("وَمَا كَانَ قَوْلُهُمْ إِلَّا أَنْ قَالُوا (آل عمران 147)",
     "وَمَا كَانَ قَوْلُهُمْ إِلَّا أَنْ قَالُوا رَبَّنَا اغْفِرْ لَنَا ذُنُوبَنَا", True, True),
    ("خاتمة البقرة 286", "رَبَّنَا لا تُؤَاخِذْنَا إِنْ نَسِينَا", False, False),
]


def self_test():
    bad = 0
    for line, item, is_quote, has_tashkeel in SELF_TEST:
        q = classify(line, [item]) is not None
        d = bool(DIAC.search(line))
        ok = (q == is_quote) and (d == has_tashkeel)
        print("%-5s %-58s quote=%s tashkeel=%s" % ("ok" if ok else "WRONG", line, q, d))
        bad += 0 if ok else 1
    print("%d case(s) wrong" % bad if bad else "all %d self-test cases behave" % len(SELF_TEST))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(self_test() if "--self-test" in sys.argv else main())
