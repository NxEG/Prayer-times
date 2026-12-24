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
