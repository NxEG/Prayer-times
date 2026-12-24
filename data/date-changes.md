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
