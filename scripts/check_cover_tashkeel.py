#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The claim on a download page about the text inside the file has to match the file.

Why this exists: every sheet carries a line about its Arabic text on its download page. On
30 Dec 2026 the reviewer found the cover of adua-quran printing «وما كان قولهم (آل عمران
147)» — a Qur'anic verse with no vowel marks at all, under a line promising them. The body
of the page was vocalised; the cover was not, and nothing measured the cover.

Two things are measured, and both are read from what was produced, never from an intention:

1. The claim. A unit's band comes from the spec that built the page; the page has to say
   what the band says (decision of 30 Dec 2026):

     full    >= 0.40 diacritics per Arabic letter  ->  «النص عربي مشكول»
     partial  > 0 and < 0.40                        ->  «النص عربي بتشكيل جزئي كما في المصدر»
     none    no diacritics at all                   ->  «النص عربي»

   The promise is read from the built page (blog/<slug>.html), so a spec edited without a
   rebuild fails instead of passing.

2. The cover. A cover line that quotes scripture must carry its tashkeel, because the page
   says the text is vocalised. How a line is judged:

   * a line is a QUOTE when, with the diacritics and the punctuation removed, it is a prefix
     of one of the unit's own item texts;
   * a quote must contain diacritics in the built cover, unless the unit is in the `none`
     band, where the page promises nothing;
   * a line that is not a quote is a label («آية الكرسي»، «خاتمة البقرة 286») and is allowed
     bare — the exception is the line's own identity, not a list someone maintains.

It reads the cover data the builder hands to the PDF (data/specs/<slug>.json, the tracked
copy tools/unit.py writes from the same spec it draws the PDF from) and the served page.

  python3 scripts/check_cover_tashkeel.py            # report and fail on any mismatch
  python3 scripts/check_cover_tashkeel.py --list     # name every offending line and unit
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
THRESHOLD = 0.40
# Two pages were built before the download line carried any claim about the text, so there is
# nothing on them to match. Their texts are vocalised (0.53 and 0.55) but they are outside the
# unit pipeline (no spec in tools/specs/), so the claim is not added by a rebuild. Named here
# so the exception is visible in every run instead of being silently skipped.
LEGACY_NO_CLAIM = {"ramadan-duas-pdf", "safar-haja-pdf"}
BANDS = ("full", "partial", "none")
CLAIM = {"full": "مشكول", "partial": "تشكيل جزئي", "none": None}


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


META = re.compile(r'<p class="dl-meta">(.*?)</p>', re.S)


def page_text(slug):
    """The claim line of the served page, or None when it was not built.

    Only the download line is read: the word «مشكول» also appears in prose elsewhere on a
    page («النصوص مشكولة من المصدر»), and a guard that greps the whole document cannot tell
    the claim from a sentence about it.
    """
    p = os.path.join(ROOT, "blog", slug + ".html")
    try:
        html = open(p, encoding="utf-8").read()
    except FileNotFoundError:
        return None
    m = META.search(html)
    return m.group(1) if m else ""


def measured_ratio(texts):
    """Diacritics per Arabic letter over the unit's own texts."""
    diac = sum(len(DIAC.findall(t)) for t in texts)
    letters = sum(len(ARABIC.findall(t)) for t in texts)
    return (diac / letters) if letters else 0.0


def band_of(d):
    """The band stored in the built spec. A spec with no band fails CLOSED.

    The old fallback read a missing field as `full` — the strongest promise — so a spec that
    predated the field, or one written by hand, would be trusted to promise tashkeel it never
    measured. A guard defaults to the weakest claim it can defend, never the strongest.
    """
    b = d.get("tashkeel_band")
    return b if b in BANDS else "none"


def piped_slugs():
    """Slugs that have a spec in tools/specs/ and can therefore be rebuilt."""
    out = set()
    for f in glob.glob(os.path.join(ROOT, "tools", "specs", "u*.py")):
        try:
            src = open(f, encoding="utf-8").read()
        except OSError:
            continue
        for m in re.finditer(r"""['"]slug['"]\s*:\s*['"]([^'"]+)['"]""", src):
            out.add(m.group(1))
    return out


def verdict(bands, bare_units, read_page):
    """(exit code, lines). bands: slug -> band. read_page(slug) -> built HTML, or None."""
    bad, notes = [], []
    for slug, band in sorted(bands.items()):
        html = read_page(slug)
        if html is None:
            bad.append("%s (page not built)" % slug)
            continue
        want = CLAIM[band]
        if slug in LEGACY_NO_CLAIM:
            if CLAIM["full"] in html or CLAIM["partial"] in html:
                bad.append("%s (legacy page now claims something it did not before)" % slug)
            continue
        if band == "none":
            if CLAIM["full"] in html or CLAIM["partial"] in html:
                bad.append("%s (band none, page still makes a claim)" % slug)
        elif band == "partial":
            if CLAIM["partial"] not in html or CLAIM["full"] in html:
                bad.append("%s (band partial, page does not say «تشكيل جزئي»)" % slug)
        else:
            if want not in html:
                bad.append("%s (band full, page does not promise «مشكول»)" % slug)
    promised = {s for s, b in bands.items() if b == "full"}
    lied = sorted(set(bare_units) & promised)
    for slug in lied:
        bad.append("%s (bare cover quotation under a page that claims tashkeel)" % slug)
    if bad:
        notes.append("FAIL: %d problem(s): %s" % (len(bad), ", ".join(bad)))
        return 1, notes
    return 0, notes


SELF_TEST = [
    # (line, item text, must be a quotation, must carry tashkeel)
    ("وما كان قولهم (آل عمران 147)",
     "وَمَا كَانَ قَوْلُهُمْ إِلَّا أَنْ قَالُوا رَبَّنَا اغْفِرْ لَنَا ذُنُوبَنَا", True, False),
    ("وَمَا كَانَ قَوْلُهُمْ إِلَّا أَنْ قَالُوا (آل عمران 147)",
     "وَمَا كَانَ قَوْلُهُمْ إِلَّا أَنْ قَالُوا رَبَّنَا اغْفِرْ لَنَا ذُنُوبَنَا", True, True),
    ("خاتمة البقرة 286", "رَبَّنَا لا تُؤَاخِذْنَا إِنْ نَسِينَا", False, False),
]

SELF_TEST_VERDICT = [
    # (bands, bare units, page bodies, expected exit code)
    ({"a": "full"}, set(), {"a": "النص عربي مشكول"}, 0),                  # promise, kept
    ({"a": "full"}, set(), {"a": "النص عربي"}, 1),                        # promise, dropped
    ({"a": "full"}, {"a"}, {"a": "النص عربي مشكول"}, 1),                  # promise, bare cover
    ({"a": "none"}, {"a"}, {"a": "النص عربي"}, 0),                        # no promise, bare cover
    ({"a": "none"}, {"a"}, {"a": "النص عربي مشكول"}, 1),                  # no promise claimed
    ({"a": "partial"}, set(), {"a": "النص عربي بتشكيل جزئي كما في المصدر"}, 0),
    ({"a": "partial"}, set(), {"a": "النص عربي مشكول"}, 1),                # partial overclaims
    ({"a": "full"}, set(), {}, 1),                                        # page not built
]


def self_test():
    bad = 0
    for line, item, is_quote, has_tashkeel in SELF_TEST:
        q = classify(line, [item]) is not None
        d = bool(DIAC.search(line))
        ok = (q == is_quote) and (d == has_tashkeel)
        print("%-5s %-58s quote=%s tashkeel=%s" % ("ok" if ok else "WRONG", line, q, d))
        bad += 0 if ok else 1
    for bands, bare, pages, want in SELF_TEST_VERDICT:
        rc, _ = verdict(bands, bare, lambda s: pages.get(s))
        ok = rc == want
        print("%-5s verdict %s bare=%s -> rc=%d (want %d)"
              % ("ok" if ok else "WRONG", bands, sorted(bare), rc, want))
        bad += 0 if ok else 1
    total = len(SELF_TEST) + len(SELF_TEST_VERDICT)
    print("%d case(s) wrong of %d" % (bad, total) if bad else "all %d self-test cases behave" % total)
    return 1 if bad else 0


def main():
    show = "--list" in sys.argv
    bad, checked, quotes = [], 0, 0
    bands, ratios = {}, {}
    for slug, d in units():
        items = [i.get("text", "") for i in d.get("items", [])]
        bands[slug] = band_of(d)
        ratios[slug] = measured_ratio(items)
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

    bare_units = {slug for slug, _, _ in bad}
    piped = piped_slugs()
    unpiped = sorted(s for s in bands if s not in piped)
    for s in unpiped:
        bands.pop(s)
        ratios.pop(s, None)
    none_band = {s for s, b in bands.items() if b == "none"}
    partial = sorted(s for s, b in bands.items() if b == "partial")
    no_band = sorted(none_band)
    in_promise = len([1 for slug, _, _ in bad if slug not in none_band])

    # Two numbers, both printed on every run. The first is the guard's verdict on the promise;
    # the second is the backlog. A unit that drops its claim moves bare lines out of the first
    # number without the text being vocalised, so the first alone would report progress that
    # did not happen. The second is the one that has to reach zero.
    print("cover lines checked: %d | quotations: %d" % (checked, quotes))
    print("quotations without tashkeel, all units: %d" % len(bad))
    print("quotations without tashkeel in units that claim tashkeel: %d   <- must be 0" % in_promise)
    print("units at full tashkeel: %d | partial: %d | none: %d"
          % (len(bands) - len(partial) - len(no_band), len(partial), len(no_band)))
    print("units not at full tashkeel (partial + none): %d   <- the number to drive to 0"
          % (len(partial) + len(no_band)))
    if partial:
        print("partial: %s" % ", ".join(partial))
    if no_band:
        print("none:    %s" % ", ".join(no_band))
    if unpiped:
        print("outside the pipeline (no spec in tools/specs/, cannot be rebuilt): %d — %s"
              % (len(unpiped), ", ".join(unpiped)))

    if not checked or not quotes:
        print("FAIL: read %d cover lines and recognised %d quotations — a guard that measures "
              "nothing is not a pass (wrong working directory, or the covers were not built)"
              % (checked, quotes))
        return 1
    rc, notes = verdict(bands, bare_units, page_text)
    for line in notes:
        print(line)
    return rc


if __name__ == "__main__":
    sys.exit(self_test() if "--self-test" in sys.argv else main())
