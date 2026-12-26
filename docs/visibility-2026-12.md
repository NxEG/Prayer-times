# The November-December 2026 visibility collapse, measured

Read from Search Console on 26 Dec 2026 (data current to 24 Dec), property
`sc-domain:prayertimessaudi.com`. Every number here is a Search Console total for the window
named beside it; nothing is estimated.

## Weekly, 1 Nov - 24 Dec

| window | clicks | impressions | avg position |
| --- | ---: | ---: | ---: |
| 1-7 Nov | 45 | 166,000 | 8.9 |
| 8-14 Nov | 33 | 117,000 | 9.3 |
| 15-21 Nov | 19 | 88,700 | 9.4 |
| 22-28 Nov | 13 | 53,000 | 9.5 |
| 29 Nov-5 Dec | 16 | 38,700 | 11.4 |
| 6-12 Dec | 30 | 49,600 | 10.0 |
| 13-19 Dec | 18 | 12,600 | 14.3 |
| 20-24 Dec (5 days) | 18 | 3,850 | 33.4 |

Two regimes, not one: a steady slide through November (166k to 53k), then a cliff.

## The day it fell off

| day | impressions |
| --- | ---: |
| 12 Dec | 4,299 |
| 13 Dec | 2,866 |
| 14 Dec | 2,763 |
| 15 Dec | 2,840 |
| 16 Dec | 2,270 |
| **17 Dec** | **397** |

17 Dec is the step: 2,270 impressions to 397 in one day, -83%, and it never recovered.

## Which pages

| class | 1-7 Nov | 20-24 Dec | note |
| --- | --- | --- | --- |
| city pages `/prayer-times-*` | 43 clicks, 166,000 impr, pos 8.9 | 6 clicks, 3,540 impr, pos 37.2 | the collapse is here |
| blog `/blog/*` | 2 clicks, 401 impr, pos 7.4 | 4 clicks, 281 impr, pos 18.9 | held |
| downloads `/downloads/*` | 0 clicks, 0 impr | 4 clicks, 252 impr, pos 17.8 | appeared and held |
| homepage | 0 clicks, 1 impr | 0 clicks, 21 impr, pos 30.8 | negligible either way |

The city pages were ~100% of impressions on 1-7 Nov. Their daily impressions fell from 23,700
to 708 (-97%). The blog and the downloads did not collapse.

## SeoCraft is not a usable control

`https://seocraft.net/` weekly impressions over the same weeks: 17, 12, 9, 5, 126, 183, 29, 75.
It did not collapse, but at that scale a comparison proves nothing either way: there was almost
nothing to lose. The domain property for seocraft.net is not on this Google account, so only the
URL-prefix property could be read.

## What this rules out

The five-page title change of 12 Dec 2026 cannot explain a step on 17 Dec across the whole city
page set, and the blog and downloads inside the same site held. The collapse is dated to the
December core update window, which is a correlation and not a proven cause: the two regimes above
started before the update (November) and the step landed inside it.

## What was checked around 17 December

**Commits on 14-18 Dec** (all of them, from `git log`): no change to `robots.txt` at all, and no
canonical or `hreflang` change on a city page. Three things touched the city pages:

- **14 Dec 12:01 and 15 Dec 11:20**: one link added inside the downloads block, to
  `/monthly-prayer-times-pdf.html`, on 73-74 city pages.
- **16 Dec 03:25**: the weekday spelling fix (`الأربعاء`, `الأحد`) restamped 74 city pages.
- **16 Dec 09:07 to 09:17**: `sitemap.xml` was live in a broken shape - 16 locs, no XML
  declaration, no closing tag - written by a publishing run from a stale template, and restored
  ten minutes later (`8b11853`). Ten minutes of an invalid sitemap cannot move a whole site.

**Nothing on 17 December itself.** The nearest events are the 16 Dec 03:25 restamp and the 10-minute
sitemap fault, both about a day before the step.

**Search Console, indexing report (data last modified 21 Dec 2026):** 289 indexed, 67 not, five
reasons: crawled - currently not indexed **58**, alternate page with a proper canonical 4, page with
a redirect 3, not found 404 1, and one more. **No `noindex` exclusion and no redirect wave.** The
city pages are still in the index; Google crawled them and declined to serve them for the queries
that used to bring the impressions.

## Reading

Not a technical break: the pages stayed indexed and the same site's blog and downloads held. The
shape - one day, one page class, crawled and not indexed afterwards - is what a re-evaluation of
template-heavy pages looks like, and it landed inside the December core update window. That is
correlation. The site did nothing on 17 Dec that would explain a step that size.
