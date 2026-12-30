# Cover lines that quote a text and carry no tashkeel — 30 Dec 2026

`python3 scripts/check_cover_tashkeel.py` reads every built cover, classifies a line as a
quotation when its letters are the opening of one of the unit's own item texts, and fails
when such a line carries no diacritics while the download page promises «النص عربي مشكول».

Measured on the build of 30 Dec 2026: **86 quotations on covers, 73 of them without
tashkeel**. Labels («آية الكرسي»، «خاتمة البقرة 286») are not quotations and are allowed
bare — the exception is the line's own identity, not a list someone maintains.

The fix is to take the cover line from the item text it summarises, which is itself copied
from the source, so the diacritics are the source's. Where a line is not worth quoting, it
becomes a label that names the subject.

## The 73 lines

- `adhkar-istighfar` — رب اغفر لي وتب علي
- `adhkar-istighfar` — اللهم اغفر لي ذنبي
- `adhkar-istighfar` — اللهم اغفر لي خطيئتي وجهلي
- `adhkar-itas` — الحمد لله
- `adhkar-khala` — اللهم إني أعوذ بك من الخبث والخبائث
- `adhkar-khala` — غفرانك
- `adhkar-majlis` — ذكر الله والصلاة على النبي
- `adhkar-marid` — لا بأس، طهور إن شاء الله
- `adhkar-nawm-istiyqaz` — سبحانك اللهم ربي، بك وضعت جنبي
- `adhkar-nawm-istiyqaz` — اللهم باسمك أموت وأحيا
- `adhkar-nawm` — باسمك اللهم أموت وأحيا
- `adhkar-nawm` — اللهم قني عذابك
- `adhkar-nawm` — الحمد لله الذي أطعمنا
- `adhkar-rad-barq` — اللهم لا تقتلنا بغضبك
- `adhkar-rad-barq` — إذا سمعتم الرعد فسبحوا
- `adhkar-rad-barq` — سبحان من يسبح الرعد بحمده
- `adhkar-siyam` — ذهب الظمأ وابتلت العروق
- `adhkar-taam-sharab` — اللهم أطعمت وأسقيت
- `adhkar-wudu-adhan` — سبحانك اللهم وبحمدك، أشهد أن لا إله إلا أنت
- `adhkar-wudu-adhan` — اللهم رب هذه الدعوة التامة، والصلاة القائمة
- `adua-ayn-hasad` — أعيذك بكلمات الله التامة
- `adua-dhurriyya` — لا إله إلا أنت سبحانك
- `adua-hawaij` — لا إله إلا أنت سبحانك
- `adua-hawaij` — اللهم إني أسألك بأن لك الحمد
- `adua-hawaij` — لا إله إلا الله الحليم الكريم
- `adua-ilm` — اللهم انفعنا بما علمتنا
- `adua-ilm` — اللهم ذكرني ما نسيت
- `adua-matar` — اللهم صيبا نافعا
- `adua-matar` — مطرنا بفضل الله ورحمته
- `adua-matar` — اللهم حوالينا ولا علينا
- `adua-mayyit` — اللهم إن فلان بن فلان في ذمتك
- `adua-mayyit` — اللهم اغفر له وارحمه واعف عنه
- `adua-mayyit` — اللهم اغفر لحينا وميتنا
- `adua-mayyit` — اللهم أنت ربها وأنت خلقتها
- `adua-mayyit` — اللهم إنه عبدك وابن عبدك
- `adua-qada-dayn` — اللهم اكفني بحلالك عن حرامك
- `adua-qada-dayn` — اللهم رب السماوات السبع
- `adua-qada-dayn` — اللهم مالك الملك
- `adua-qada-dayn` — اللهم إني أعوذ بك من الهم والحزن
- `adua-rizq` — اللهم أصلح لي ديني ووسع علي في ذاتي
- `adua-rizq` — اللهم اغفر لي واهدني وارزقني
- `adua-shifa` — أذهب البأس رب الناس
- `adua-shifa` — أعوذ بالله وقدرته
- `adua-shifa` — ربنا الله الذي في السماء
- `adua-thabat-iman` — اللهم يا مصرف القلوب
- `adua-thabat-iman` — يا مقلب القلوب ثبت قلبي
- `adua-thabat-iman` — اللهم إني أسالك الثبات
- `athkar-sabah-masaa` — اللهم بك أصبحنا
- `athkar-sabah-masaa` — سبحان الله وبحمده مئة مرة
- `athkar-sabah-masaa` — أصبحنا على فطرة الإسلام
- `dua-suq` — لا إله إلا الله وحده لا شريك له
- `hajj-umrah-duas` — لبيك اللهم لبيك، لبيك لا شريك لك لبيك
- `hajj-umrah-duas` — باسم الله، والله أكبر
- `istiftah-dua` — سبحانك اللهم وبحمدك
- `istiftah-dua` — اللهم باعد بيني وبين خطاياي
- `istiftah-dua` — وجهت وجهي للذي فطر
- `istikhara-dua` — اللهم إني أستخيرك بعلمك
- `masjid-dua` — اللهم افتح لي أبواب رحمتك
- `masjid-dua` — اللهم إني أسألك من فضلك
- `qunut-dua` — اللهم إني أعوذ برضاك من سخطك
- `ruku-adhkar` — سبحان ربي العظيم
- `ruku-adhkar` — سبوح قدوس
- `ruku-adhkar` — سبحانك اللهم ربنا وبحمدك
- `ruku-adhkar` — اللهم لك ركعت
- `ruku-adhkar` — سبحان ذي الجبروت
- `salah-adhkar` — أستغفر الله
- `salah-adhkar` — لا إله إلا الله وحده
- `salah-adhkar` — آية الكرسي
- `sujud-adhkar` — سبحان ربي الأعلى
- `sujud-adhkar` — سبوح قدوس
- `sujud-adhkar` — سبحانك اللهم ربنا وبحمدك
- `sujud-adhkar` — اللهم لك سجدت
- `sujud-adhkar` — سبحان ذي الجبروت

## Progress — 30 Dec 2026

The builder (`tools/unit.py`) now cuts a cover line that opens with one of the sheet's own texts
out of that text, so the diacritics come from the source and nobody retypes scripture. Two
batches rebuilt: **73 → 43 quotations without tashkeel** (measured on `data/specs/`, the tracked
copy the builder writes, at HEAD 5ef8161 on 30 Dec 2026: 178 cover lines, 90 quotations, 43 bare). Page bodies were compared before and
after: identical apart from the stated file size, which follows the file.

## The part the builder cannot fix

`adhkar-rad-barq`, `adua-hawaij`, `adua-matar` (and any unit in the same state) carry **item
texts with no diacritics at all**. A cover line cut from an unvocalised text stays unvocalised,
so these sheets claim «النص عربي مشكول» while neither the body nor the cover carries tashkeel.
Fixing them means re-copying those texts from the source with their vowel marks — a content
fix, not a formatting one — and it is the next thing to do on this list.

## Result, 30 Dec 2026 (end of day)

`python3 scripts/check_cover_tashkeel.py` now prints:

```
cover lines checked: 178 | quotations: 90 | quotations without tashkeel: 29
units that declare their sheet is not vocalised: 13 — their pages drop the promise
```

Zero undeclared bare quotations, so the CI step is a blocking gate (no `continue-on-error`).

The 29 remaining bare lines sit in 13 units whose source page carries no vowel marks at all.
For those, the honest fix was not to add tashkeel but to stop the page claiming it: each spec
declares `vocalised: False` and `tools/unit.py` prints «النص عربي» without «مشكول».

Units that declare it (all 13 verified against their built page):
adhkar-marid · adhkar-rad-barq · adua-ayn-hasad · adua-dhurriyya · adua-hawaij · adua-ilm ·
adua-matar · adua-mayyit · adua-qada-dayn · adua-shifa · adua-thabat-iman · dua-suq ·
salah-adhkar

Source diacritic ratio (diacritics per Arabic letter) in `tools/sources/` for those units:
0.01–0.20, i.e. none of them is a vocalised text. `adua-mayyit` is the one unit where a
vocalised source exists for part of it (dorar.net/azkar/adhkar/468 renders the first du'a with
its takhrij); the other four du'as in that sheet would have to come from elsewhere.

### Limits of this guard

* It judges the cover, not the body. A body line that lost its tashkeel still passes.
* For a declared unit it trusts the declaration that the source is unvocalised; it verifies
  only that the page dropped the promise. A unit wrongly declared silent would pass quietly.
* A unit with no built page fails, so the guard must run after a build (CI builds first).
