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

## Coverage check done on 29 Dec (four fatwas checked, all already covered)
Before writing tomorrow's units, know that these were checked and rejected for duplication, not for lack of text:

| fatwa checked | what it contains | why it was rejected |
|---|---|---|
| 313450 أدعية من الكتاب والسنة للتداوي | rich: Bukhari/Muslim ruqya with المعوذات, «أذهب الباس رب الناس», دعاء يونس, and more | `blog/ruqya-sharia.html` and `blog/adua-shifa.html` already publish these |
| 19900 أذكار وأدعية للشفاء | shifa texts | `blog/adua-shifa.html` + `blog/adhkar-marid.html` |
| 22644 دعاء دخول السوق | market dua | `blog/dua-suq.html` |
| 13606 ما يستحب عند قدوم المولود | newborn | `blog/adhkar-mawlud.html` + `blog/adua-dhurriyya.html` |

**The lesson for the next unit:** the dua/adhkar space is now densely covered (49 pages). A fatwa having quotable text is no longer enough; check `blog/` titles first, then look for a topic that has no page at all.

## Candidate gaps (unverified — confirm the page is absent AND the source has quotable text before writing)
- **المطر والاستسقاء:** `adhkar-riyah-matar` covers wind only. A rain dua («اللهم صيبًا نافعًا») + istisqa page may be missing. The istisqa material on islamweb is a fiqh chapter, so any fiqh statement must stay attributed to the chapter, not written by us.
- **الأدعية القرآنية كاملة:** `adua-dhurriyya`, `adua-walidayn` and `dua-walidayn` quote ayat inside narrow topics, but there is no page collecting the Quranic duas as a set. Source must be the Quran text itself (King Saud University e-mushaf), not a fatwa quoting it.
- **أدعية دخول المدينة أو البلد** — check whether anything covers it; `adhkar-safar` covers travel, not arrival at a place.

**Published since this note (29 Dec):** `adua-matar` (rain, 5 texts) · `adua-quran` (4 Quranic duas) · `adhkar-rad-barq` (thunder and lightning, 3 texts). The rain, Quran and thunder gaps named above are now closed.

## قاعدة النقل القرآني (ملزمة، من 29 ديسمبر 2026)
أي نص قرآني يُنقل في صفحة أو ملف يجب أن يقول صريحًا: **كامل أو مقتطع**.
- **الكامل:** يُنقل من أول الآية إلى آخرها، والمرجع يقول «الآية N كاملة».
- **المقتطع:** يُعلَّم بعلامة قطع «…» في أوله، ويُكتب تحته سطر صريح «خاتمة الآية، وليست الآية كلها» مع أول الآية المحذوف، **والمرجع يقول «خاتمة الآية N» لا «الآية N»**.
- **الغلاف:** أي عدد مكتوب عليه («أربعة أدعية») يجب أن يطابق عدد العناصر المعروضة تحته بالعدّ.
- **عنوان ملف الـPDF (metadata):** يأتي من `spec['pdf_title']` وإلا من `cover_title`، ولا يكون اسم الملف. أُصلح في `tools/pdfgen.py` (29 ديسمبر). **الملفات القديمة تحمل اسم الملف كعنوان حتى يُعاد بناؤها** — يُعاد بناء كل وحدة عند أول تعديل عليها.
- سبب القاعدة: صفحة قالت «بنصها» وكانت آيتان فيها مقتطعتين بلا علامة (مراجعة main، 29 ديسمبر). القرآن ليس موضع اختصار صامت.
- **العدّ قبل النشر (ملزمة، من 29 ديسمبر):** «النص كامل» ادعاء بيتحقق بالعدّ مش بالإحساس. **بعد أى نص قرآنى: عدّ الكلمات وقارن بمرجع (`quran-simple` عند المراجع).** مثال من 29 ديسمبر: آل عمران 147 = **19 كلمة**؛ نقل 29 كلمة كان معناه 147 + 148، والمرجع قال «الآية 147 كاملة» — **آية كاملة منسوبة لرقم غلط أخطر من نص ناقص، لأن النقص بيبان والنسب الغلط بيعدّى.** والعلامه العمليه: **قوس المصدر [السورة:الآية] بيرسم حد الآية** — ما تقراش بعده من صفحه تفسير بتكمل للآية اللى بعدها.
