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
    declared = {slug for slug, d in units() if d.get("vocalised") is False}
    bare_units = {slug for slug, _, _ in bad}
    in_promise = len([1 for slug, _, _ in bad if slug not in declared])
    if show:
        for slug, line, src in bad:
            print("%-28s %s\n%28s (from) %s" % (slug, line, "", src[:90]))
        for slug in sorted(declared):
            print("%-28s declares vocalised: false" % slug)
    # Two numbers, both printed on every run. The first is the guard's verdict; the second is
    # the backlog. A unit that drops the promise moves its bare lines out of the first number
    # without the text being vocalised, so the first number alone would report progress that
    # did not happen. The second is the one that has to reach zero.
    print("cover lines checked: %d | quotations: %d" % (checked, quotes))
    print("quotations without tashkeel, all units: %d" % len(bad))
    print("quotations without tashkeel in units that promise «مشكول»: %d   <- must be 0"
          % in_promise)
    print("units declaring not-vocalised: %d   <- the number to drive to 0" % len(declared))
    if not checked or not quotes:
        print("FAIL: read %d cover lines and recognised %d quotations — a guard that measures "
              "nothing is not a pass (wrong working directory, or the covers were not built)"
              % (checked, quotes))
        return 1
    rc, msg = verdict(bare_units, declared, page_text)
    if rc:
        print(msg)
    return rc


def page_text(slug):
    """The served page, or None when it was not built — a missing page is not a pass."""
    p = os.path.join(ROOT, "blog", slug + ".html")
    try:
        return open(p, encoding="utf-8").read()
    except FileNotFoundError:
        return None


def verdict(bare_units, declared, read_page):
    """(exit code, message). read_page(slug) -> built HTML, or None when it is missing."""
    liars = sorted(set(bare_units) - set(declared))
    if liars:
        return 1, ("FAIL: %d unit(s) carry bare quotations while their page still promises "
                   "«النص عربي مشكول»: %s" % (len(liars), ", ".join(liars)))
    stale = []
    for slug in sorted(declared):
        html = read_page(slug)
        if html is None:
            stale.append("%s (page not built)" % slug)
        elif "النص عربي مشكول" in html:
            stale.append("%s (page still promises)" % slug)
    if stale:
        return 1, ("FAIL: %d unit(s) declare vocalised: false but their built page still "
                   "promises «النص عربي مشكول»: %s" % (len(stale), ", ".join(stale)))
    return 0, ("units that declare their sheet is not vocalised: %d — their pages drop the "
               "promise" % len(declared))


SELF_TEST = [
    # (line, item text, must be a quotation, must carry tashkeel)
    ("وما كان قولهم (آل عمران 147)",
     "وَمَا كَانَ قَوْلُهُمْ إِلَّا أَنْ قَالُوا رَبَّنَا اغْفِرْ لَنَا ذُنُوبَنَا", True, False),
    ("وَمَا كَانَ قَوْلُهُمْ إِلَّا أَنْ قَالُوا (آل عمران 147)",
     "وَمَا كَانَ قَوْلُهُمْ إِلَّا أَنْ قَالُوا رَبَّنَا اغْفِرْ لَنَا ذُنُوبَنَا", True, True),
    ("خاتمة البقرة 286", "رَبَّنَا لا تُؤَاخِذْنَا إِنْ نَسِينَا", False, False),
]


SELF_TEST_VERDICT = [
    # (bare units, declared units, page bodies, expected exit code)
    ({"a"}, {"a"}, {"a": "النص عربي · بلا تسجيل"}, 0),          # declared, page dropped it: pass
    ({"a"}, {"a"}, {"a": "النص عربي مشكول"}, 1),                # declared, page still promises: fail
    ({"a"}, set(), {"a": "النص عربي مشكول"}, 1),                # not declared, bare: fail
    ({"a"}, {"a"}, {}, 1),                                       # declared, page not built: fail
]


def self_test():
    bad = 0
    for bare, declared, pages, want in SELF_TEST_VERDICT:
        rc, msg = verdict(bare, declared, lambda s: pages.get(s))
        ok = rc == want
        print("%-5s verdict bare=%s declared=%s -> rc=%d (want %d)" % ("ok" if ok else "WRONG", sorted(bare), sorted(declared), rc, want))
        bad += 0 if ok else 1
    for line, item, is_quote, has_tashkeel in SELF_TEST:
        q = classify(line, [item]) is not None
        d = bool(DIAC.search(line))
        ok = (q == is_quote) and (d == has_tashkeel)
        print("%-5s %-58s quote=%s tashkeel=%s" % ("ok" if ok else "WRONG", line, q, d))
        bad += 0 if ok else 1
    total = len(SELF_TEST) + len(SELF_TEST_VERDICT)
    print("%d case(s) wrong of %d" % (bad, total) if bad else "all %d self-test cases behave" % total)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(self_test() if "--self-test" in sys.argv else main())
