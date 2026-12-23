# Prayer PDF units — build notes and what is still owed

_Last updated: 23 December 2026._

## Build recipe that works
```
cd /path/to/prayer
PRAYER_REPO=$PWD PRAYER_WORK=$PWD/tools/work PRAYER_COVERS=$PWD/tools/covers python3 tools/specs/uNN.py
PRAYER_REPO=$PWD tools/pray_push.sh
```
- `PRAYER_WORK` must be set, otherwise `pdfgen.py` writes the PDF to `/tmp` and `unit.py` crashes reading `pdfinfo`.
- `tools/unit.py` emits the Organization `#org` node itself since 23 Dec (the guard refused a page that referenced it without defining it).
- Verify the page against the source with an NFC + whitespace-normalised substring check, then read the PDF pages as images. `pdftotext` output is unusable for Arabic (ligature and bidi garbling), so it cannot prove the text.

## Language rule (binding, from 23 Dec 2026)
Every page and every PDF on this site is written in Modern Standard Arabic. No Egyptian colloquial in prose, headings, FAQ answers, or the PDF text. The quoted adhkar and hadith stay verbatim as taken from the source, diacritics included. The same rule applies to SeoCraft.

## Numerals rule (binding, from 23 Dec 2026)
Western digits 0-9 everywhere on both sites: prices, counts, dates, headings, tables, FAQs. Never Arabic-Indic numerals (٠١٢٣٤٥٦٧٨٩), and no Arabic decimal or thousands separators (٫ ٬). The only exception is a religious text quoted verbatim that contains a numeral, and even then the numeral stays exactly as the source prints it.

## dorar.net access
`web_fetch` and `curl` both return 403 since 23 Dec 2026. The cloud browser gets through on config-b: guidance, acquire, navigate-and-read, then release with an outcome report.

## Units still owed (page + PDF + cover + thumb + card + articles.xml + in-link, one commit)
| slug | source | status |
|---|---|---|
| `adhkar-taam-sharab` | dorar azkar/adhkar/367 | published 23 Dec |
| `dua-zawaj` | azkar page «ثالثًا: ما يدعو به إذا تزوّج» (fetched 22 Dec) | text in hand |
| `adhkar-baad-adhan` | azkar page «ثالثًا: بعد الأذان» (fetched 22 Dec) — two items only, thin for a unit | text in hand |
| `adhkar-masjid` | chapter 4: دعاء دخول المسجد والخروج منه | needs a browser fetch |
| `adhkar-wudu`, `adhkar-siyam`, `adhkar-hajj-umrah` | not yet sourced | needs a browser fetch |

## Keeping the text verbatim without retyping
Strip the diacritics to locate start and end anchors, keep a plain-to-source index map, slice the original string, then extend the end past trailing diacritics. The five texts of `u36` were extracted this way from the source file, which is why they match the source character for character.
