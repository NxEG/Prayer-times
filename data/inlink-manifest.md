# Injected internal links — who injects what, into which page

Generated from `tools/specs/u*.py` and `tools/specs/_archive/u*.py` (`inlink`, `inlink_label`, `inlink_after`). One row per real injection: an archived spec that declares the same injection as an active one is dropped. A page rebuilt from its spec loses these, so `tools/unit.py` re-injects them after every build and `scripts/check_inlinks.py` fails the publish if one is missing or has drifted away from its heading.

| unit (source page) | injected into | anchor text | placed before |
|---|---|---|---|
| `adhkar-zawaj` | `blog/adhkar-bayt-dukhul-khuruj.html` | أذكار الزواج PDF | كيف تستخدم الملف |
| `adhkar-riyah-matar` | `blog/adhkar-hamm-karb.html` | أذكار الريح PDF | كيف تستخدم الورقة |
| `adhkar-majlis` | `blog/adhkar-itas.html` | أذكار المجلس PDF | كيف تستخدم الملف |
| `adhkar-nawm` | `blog/adhkar-itas.html` | أذكار النوم PDF | كيف تستخدم الورقة |
| `adhkar-istighfar` | `blog/adhkar-majlis.html` | أذكار الاستغفار PDF | ما ليس في الورقة |
| `ruqya-sharia` | `blog/adhkar-marid.html` | الرقية الشرعية: النصوص الثابتة PDF | كيف تستخدم الملف |
| `adhkar-hamm-karb` | `blog/adhkar-musiba.html` | أذكار الهم والكرب PDF | كيف تستخدم الورقة |
| `adhkar-ruya-ahlam` | `blog/adhkar-nawm-istiyqaz.html` | أذكار الرؤى والأحلام PDF | كيف تستخدم الملف |
| `athkar-sabah-masaa` | `blog/adhkar-nawm-istiyqaz.html` | أذكار الصباح والمساء PDF | كيف تستخدم الملف |
| `qunut-dua` | `blog/adhkar-nawm-istiyqaz.html` | دعاء القنوت في الوتر PDF | كيف تستخدم الملف |
| `adhkar-kusuf-hilal` | `blog/adhkar-riyah-matar.html` | أذكار الكسوف ورؤية الهلال PDF | كيف تستخدم الورقة |
| `adhkar-taam-sharab` | `blog/adhkar-riyah-matar.html` | أذكار الطعام والشراب PDF | كيف تستخدم الورقة |
| `dua-zawaj` | `blog/adhkar-taam-sharab.html` | دعاء الزواج PDF | كيف تستخدم الورقة |
| `adhkar-mawlud` | `blog/adhkar-zawaj.html` | أذكار المولود والذرية PDF | كيف تستخدم الورقة |
| `adhkar-bayt-dukhul-khuruj` | `blog/athkar-sabah-masaa.html` | أذكار البيت PDF | كيف تستخدم الملف |
| `adhkar-itas` | `blog/athkar-sabah-masaa.html` | أذكار العطاس PDF | كيف تستخدم الملف |
| `salah-adhkar` | `blog/athkar-sabah-masaa.html` | أذكار بعد الصلاة PDF | كيف تستخدم الملف |
| `adhkar-itas` | `blog/dua-zawaj.html` | أذكار العطاس PDF | كيف تستخدم الورقة |
| `adhkar-eid` | `blog/hajj-umrah-duas.html` | أذكار العيد والتكبير PDF | كيف تستخدم الملف |
| `talbiyah-sigha` | `blog/hajj-umrah-duas.html` | التلبية: صيغها الثابتة وتخريجها PDF | كيف تستخدم الملف |
| `sujud-adhkar` | `blog/istiftah-dua.html` | أدعية السجود PDF | كيف تستخدم الورقة |
| `adhkar-siyam` | `blog/ramadan-duas-pdf.html` | أذكار الصيام PDF | ما لا يثبت من أدعية الإفطار |
| `tashahhud-sigha` | `blog/ruku-adhkar.html` | صيغ التشهد PDF | كيف تستخدم الورقة |
| `adhkar-safar` | `blog/safar-haja-pdf.html` | أذكار السفر: الوداع والنزول والرجوع PDF | <h2>المصدر والمنهج</h2> |
| `istikhara-dua` | `blog/safar-haja-pdf.html` | دعاء الاستخارة PDF | المصدر والمنهج |
| `adhkar-taam-sharab` | `blog/salah-adhkar.html` | أذكار الطعام والشراب PDF | كيف تستخدم الملف |
| `istiftah-dua` | `blog/salah-adhkar.html` | أدعية الاستفتاح PDF | كيف تستخدم الملف |
| `ruku-adhkar` | `blog/sujud-adhkar.html` | أذكار الركوع PDF | كيف تستخدم الورقة |
| `jumua-surahs` | `blog/tashahhud-sigha.html` | ما يُقرأ في صلاة الجمعة PDF | كيف تستخدم الورقة |
| `salah-ala-nabi-sigha` | `blog/tashahhud-sigha.html` | الصلاة على النبي صلى الله عليه وسلم: الصيغ الخمس PDF | كيف تستخدم الورقة |

Total: 30 injected links across 20 pages.
