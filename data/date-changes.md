# Visible date changes on published pages

A date a reader can see must not move without a record: otherwise a correction and a
regression look the same from the outside.

## 2026-12-24 · `blog/adhkar-itas.html` and its PDF cover

- **before (09:37)**: «تاريخ الأخذ: 24 ديسمبر 2026»
- **after (13:39)**: «تاريخ الأخذ: 22 ديسمبر 2026»
- **now (13:45)**: «تاريخ النشر: 24 ديسمبر 2026»
- **why**: the label promised the date the sources were read, and nothing in the repo
  recorded that date, so the value could only be a guess. The label now says what the repo
  can prove: the page's own publish date. The 22 was a batch value applied to six units; it
  has been withdrawn. A `date_acquired` field stays available in a spec for the day the read
  date is actually recorded somewhere.

## 2026-12-24 · publish dates corrected against git

The cover line now reads «تاريخ النشر» and takes its value from `date_published`. Two of the
four units rebuilt today had an older version under the same URL, so their publish date is
the git first-add, not today:

| page | first commit that added it | date_published now | dateModified |
|---|---|---|---|
| `blog/adhkar-itas.html` | `be99b37`, 2026-12-16 | 2026-12-16 | 2026-12-24 |
| `blog/adhkar-taam-sharab.html` | `db6753e`, 2026-12-14 | 2026-12-14 | 2026-12-24 |
| `blog/dua-zawaj.html` | `8b09e23`, 2026-12-24 | 2026-12-24 | 2026-12-24 |
| `blog/adhkar-nawm.html` | `bfcd3ff`, 2026-12-24 | 2026-12-24 | 2026-12-24 |

`git log --diff-filter=A --follow` follows renames and reported 14/15 December for files that
did not exist under those paths at all; the dates above come from `--diff-filter=A` without
`--follow`, which is the commit that actually created the path.

## 2026-12-24 · three more publish dates corrected (u33/u34/u35)

The auditor found three more units whose `datePublished` had moved to the day they were
rewritten. Their URLs existed before those specs did: u33/u34/u35 were born on 22 December and
the publish date travelled with the batch. Their `dateModified` (24 and 22) was already correct
and was left alone.

| page | before | after | why | commit |
|---|---|---|---|---|
| `blog/adhkar-hamm-karb.html` | 2026-12-22 | **2026-12-15** | `datePublished` moved to the rewrite date when u33 was written on 22 Dec; the URL was first published by `3b254e8` on 15 Dec | `596ceb7` |
| `blog/adhkar-riyah-matar.html` | 2026-12-22 | **2026-12-14** | same, for u34; the URL was first published by `db6753e` on 14 Dec | `596ceb7` |
| `blog/adhkar-kusuf-hilal.html` | 2026-12-22 | **2026-12-17** | same, for u35; the URL was first published by `770fdb5` on 17 Dec | `596ceb7` |

With these three, every visible date change made today is recorded before and after: the four
units above and these three. The rule the pattern produced, written down because it repeated
three times in one day: **a value that belongs to one unit, but was set once for a batch, is
wrong in every unit of that batch that existed before it.** A field describing a unit has to be
verified against that unit's own record, not against the batch it was born in.

## 28-unit date table (verified 2026-12-24, `git log --diff-filter=A`, no --follow)

| unit | slug | `date_published` | first commit of the URL | commit | |
|---|---|---|---|---|---|
| u10.py | `adhkar-safar` | 2026-12-17 | 2026-12-17 | `770fdb5` | OK |
| u12.py | `adhkar-ruya-ahlam` | 2026-12-17 | 2026-12-17 | `770fdb5` | OK |
| u13.py | `adhkar-zawaj` | 2026-12-18 | 2026-12-18 | `7b3fc23` | OK |
| u14.py | `adhkar-mawlud` | 2026-12-18 | 2026-12-18 | `7b3fc23` | OK |
| u15.py | `adhkar-majlis` | 2026-12-18 | 2026-12-18 | `7b3fc23` | OK |
| u16.py | `adhkar-eid` | 2026-12-19 | 2026-12-19 | `0367b8e` | OK |
| u17.py | `adhkar-istighfar` | 2026-12-19 | 2026-12-19 | `0367b8e` | OK |
| u18.py | `qunut-dua` | 2026-12-19 | 2026-12-19 | `0367b8e` | OK |
| u19.py | `istiftah-dua` | 2026-12-20 | 2026-12-20 | `ba9e141` | OK |
| u20.py | `adhkar-siyam` | 2026-12-20 | 2026-12-20 | `ba9e141` | OK |
| u21.py | `sujud-adhkar` | 2026-12-20 | 2026-12-20 | `ba9e141` | OK |
| u22.py | `ruku-adhkar` | 2026-12-21 | 2026-12-21 | `279dcb3` | OK |
| u23.py | `tashahhud-sigha` | 2026-12-21 | 2026-12-21 | `279dcb3` | OK |
| u24.py | `jumua-surahs` | 2026-12-21 | 2026-12-21 | `279dcb3` | OK |
| u25.py | `salah-ala-nabi-sigha` | 2026-12-21 | 2026-12-21 | `5e9827d` | OK |
| u26.py | `talbiyah-sigha` | 2026-12-21 | 2026-12-21 | `11c5a7d` | OK |
| u27.py | `ruqya-sharia` | 2026-12-21 | 2026-12-21 | `2acfca8` | OK |
| u28.py | `athkar-sabah-masaa` | 2026-12-10 | 2026-12-10 | `435b481` | OK |
| u29.py | `istikhara-dua` | 2026-12-13 | 2026-12-13 | `7e1ec59` | OK |
| u30.py | `salah-adhkar` | 2026-12-13 | 2026-12-13 | `7212858` | OK |
| u32.py | `adhkar-bayt-dukhul-khuruj` | 2026-12-15 | 2026-12-15 | `3b254e8` | OK |
| u33.py | `adhkar-hamm-karb` | 2026-12-15 | 2026-12-15 | `3b254e8` | OK |
| u34.py | `adhkar-riyah-matar` | 2026-12-14 | 2026-12-14 | `db6753e` | OK |
| u35.py | `adhkar-kusuf-hilal` | 2026-12-17 | 2026-12-17 | `770fdb5` | OK |
| u36.py | `adhkar-taam-sharab` | 2026-12-14 | 2026-12-14 | `db6753e` | OK |
| u37.py | `dua-zawaj` | 2026-12-24 | 2026-12-24 | `8b09e23` | OK |
| u38.py | `adhkar-itas` | 2026-12-16 | 2026-12-16 | `be99b37` | OK |
| u39.py | `adhkar-nawm` | 2026-12-24 | 2026-12-24 | `bfcd3ff` | OK |

28 units, 0 mismatches. `date_published` = the day the URL was first published.

## 2026-12-24 · eight PDF covers corrected by the rebuild

The rebuild took each cover's date from the page's own `date_published`. Eleven covers had been
carrying a batch value instead, so their date moved; three of those eleven are the u33/u34/u35
units already recorded above, and these eight are the rest. Every "before" below was read out of
the PDF committed at `b48a21f` (`pdftotext -f 1 -l 1`), not taken from a report.

| PDF | cover before | cover after | why | commit |
|---|---|---|---|---|
| `blog/files/athkar-sabah-masaa.pdf` | 2026-12-22 | **2026-12-10** | the cover held a batch value, not the page's publish date; the rebuild filled it from `date_published` | `596ceb7` |
| `blog/files/istikhara-dua.pdf` | 2026-12-21 | **2026-12-13** | same | `596ceb7` |
| `blog/files/salah-adhkar.pdf` | 2026-12-21 | **2026-12-13** | same | `596ceb7` |
| `blog/files/adhkar-bayt-dukhul-khuruj.pdf` | 2026-12-22 | **2026-12-15** | same | `596ceb7` |
| `blog/files/adhkar-istighfar.pdf` | 2026-12-21 | **2026-12-19** | same | `596ceb7` |
| `blog/files/sujud-adhkar.pdf` | 2026-12-21 | **2026-12-20** | same | `596ceb7` |
| `blog/files/salah-ala-nabi-sigha.pdf` | 2026-12-22 | **2026-12-21** | same | `596ceb7` |
| `blog/files/talbiyah-sigha.pdf` | 2026-12-22 | **2026-12-21** | same | `596ceb7` |

`athkar-sabah-masaa` is the worst of them: its cover said 22 December while its page had been
published on 10 December, a twelve-day gap in the one signal a reader uses for freshness.

**The `22` pattern, in one place.** `2026-12-22` was a batch value: set once for a run and
written into every unit that run touched, including units that already existed. It reached
u33/u34/u35, the eight covers above, and `adhkar-itas`.

Counting everything corrected today, by measurement rather than by memory: **11 PDF covers
moved** (the eight above plus u33/u34/u35) and **15 units had a date value change** (those 11
plus the four in the first table). Separately, the label itself moved from «تاريخ الأخذ» to
«تاريخ النشر» on the 24 units that still carried the old one; that is a wording change, not a
date change, and it is described in the second section.

## 2026-12-24 · `adhkar-taam-sharab` gained the after-eating chapter

The URL and the title promise «أذكار الطعام والشراب», but after the rewrite (u36) the page carried
the naming chapter only: a reader searching «دعاء بعد الأكل» landed on a page without it, and no
other page covered it. The chapter was added to the same page rather than a new one, because a
second page on the same topic is near-duplicate content.

- **`datePublished`**: 2026-12-14, unchanged. The URL was not republished.
- **`dateModified`**: 2026-12-24, unchanged in value because the page already carried today's
  date; the content did move (5 texts → 10), and the PDF cover date stays 2026-12-14 because it
  shows the publish date, not the edit date.
- **what was added**: items 6-10, the five texts of «رابعًا: ما يُقال بعد الفراغ من الطعام أو
  الشراب» from dorar.net/azkar/adhkar/371, each with its takhrij as the source states it. Verified
  against the source text: items 7 and 8 match word for word contiguously; 6, 9 and 10 match every
  word in order, with only the source's own bracketed commentary excluded from the card.
- **commit**: `378025a`, corrected in `CORRECT_HASH`

**Corrections after review (same day).** Two facts in the added cards were wrong and one
claim was too strong:

| what | was | now |
|---|---|---|
| card 10, al-Hakim's number | (2029) | **(2003)** — the number printed on the source page. The 2029 came from a different dorar page and was carried over by mistake. |
| card 9, book name | «العلم المهيب» | **«العلم الهيب في شرح الكلم الطيب»**. The source page prints «المهيب»; the name is corrected here rather than copied, so this card is no longer a literal transcription of the source's wording. |
| card 9, takhrij | presented as the source's | The source page says only «تقدَّم تخريجه» for this hadith, so the detail is now labelled **«التخريج المكمَّل من مصادر أخرى»** and `method_ul`/`method_p` say so on the page. |

The rule this produced: when a page says it copied a source, every number and every book
name has to match that source. Completing from other sources is allowed, but it has to be
named as completion - claiming a copy that did not happen is the defect, not the difference.

## Note: the date guard on a shallow clone

Run on a `--depth 3` clone, `scripts/check_pdf_dates.py` reports 26 of 28 units as FAIL. That is
not a site problem: with three commits of history, "the first commit that added this URL" is the
oldest commit in the clone, so nearly every publish date looks wrong. The guard is right to fail
- a guard that fails when its evidence is missing is worth more than one that passes on history
it never verified - but the result is only readable with full history (`git fetch --unshallow`).
