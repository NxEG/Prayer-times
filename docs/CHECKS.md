# What the guards check, and what they knowingly do not

Written 23 Dec 2026, after a day spent closing holes in the sitemap and price guards.
Each guard below is real: it has been shown to fail on the case it is meant to catch.

## The guards

| guard | where | asks |
|---|---|---|
| `check_sitemaps.py` | all four repos | does every sitemap parse and keep its required pages; does each `lastmod` agree with the page's `dateModified`; did `dateModified` move when the visible body moved **and only then**; did a date move backwards (warn); did a listed URL disappear (warn) |
| `check_prices.py` | SeoCraft | is every price the JSON-LD declares visible in the text; did the declared prices change while the visible ones did not; the reverse |
| `check_structured_data.py` | all four repos | does every page's JSON-LD parse and satisfy the schema rules, with a self-test that must fail on eight of nine fixtures |
| `stamp_lastmod.py` | Prayer, SeoCraft | writes each sitemap `lastmod` from the page's own `dateModified` |
| `check_review_gate.py` | SeoCraft | did a price page or a package comparison change in this run, and does `review/approved.json` hold an independent reviewer's pass for exactly that text |

## Blind spots, on purpose

1. **Changes outside HTML are not content changes.** CSS, JS, images, `robots.txt` and redirects can change how a page looks or behaves without moving its `dateModified`. That follows the rule that the date means the page's own visible text changed. A page that only *looks* different has not changed its content.
2. **Two points, not a history.** The guards compare the working tree against the commit the branch was on before the run (see below). An edit made and reverted between two runs leaves no trace, and that is accepted: the alternative is storing every intermediate state.
3. **A page removed from both the site and the sitemap in the same commit is only a warning.** Deletion is sometimes correct. The warning exists so a person sees it, not so a job fails.
4. **Pages with no `dateModified` are outside the freshness question.** SeoCraft has four such pages (404, paysky, paysky2, seox) with no content JSON-LD block to carry a date; an invented date would be worse than none. Any page that gains a date joins the guard.
5. **The review gate cannot prove who approved.** It proves an entry exists for exactly the text about to publish, and the entry names the reviewer and the message the verdict arrived in. Authorship is not something a file can prove, which is why the publisher writes the entry only after the verdict arrives.
6. **The guard only runs where a workflow calls it.** A site with no workflow has no guard, which is exactly how the 22 Dec incident happened in SeoCraft while Prayer was already covered.

## The reference: what the comparison is against

Every freshness question needs a "before". Getting it wrong does not fail loudly; it
answers ok. On 23 Dec 2026 the push path used `origin/main`, which on a push already
holds the pushed commit, so the guard was asking the new content whether it matched the
new content. A commit that changed a page's visible body and left `dateModified` frozen
passed as ok on SeoCraft, YES999 and asafractions. A guard that cannot fail is not a guard.

The reference is now `github.event.before`: the SHA the branch pointed at before the push,
which GitHub supplies and which is right by definition whether the push held one commit or
ten. The workflows pass it in as `BASE_REF` and check out with `fetch-depth: 0` so the SHA
is present locally. It is empty on `schedule`, `workflow_dispatch` and `pull_request`, and
there the guard falls back to `origin/main`, which is correct because the run's own commit
has not happened yet. Every run prints the reference it used, so a log shows whether the
comparison was against something real.

Proved on a real clone of each of the three push-path repos, three cases each:
body changed with the date frozen and `BASE_REF` = the commit before it → exit 1; the same
commit with no `BASE_REF` and `origin/main` moved onto it (the old reference) → exit 0,
which is what made the hole invisible; body changed with the date moved → exit 0. Prayer
runs this check before its own commit, so `origin/main` is already the right answer there;
`BASE_REF` is wired on all four so one rule covers every shape.

## If the deploy workflow breaks

SeoCraft and YES999 now publish only through `deploy pages`, where the review gate is a job
the deploy depends on. That is the right place for the gate and it creates a new way to fail:
a broken gate or a broken deploy leaves the site on an older version with nothing saying so.
Two alarms cover it - an issue labelled `deploy-blocked` from the workflow, and the daily
`deploy check` that compares the live bytes with `main`. If either fires, this is the order:

1. **Read which half failed.** In the run, `gate` failing means a page needed a review; the
   site is fine and current. `deploy` failing means the site is behind. The alert issue says
   which, with the run link.
2. **A deploy-step failure, first try:** run the workflow again from scratch
   (`workflow_dispatch`). Do not re-run only the failed job: `deploy-pages` fails again
   because the re-run uploads a second artifact named `github-pages` (seen 23 Dec 2026).
3. **Still failing after one clean re-run:** restore publishing from the branch, which is
   one call, and it is reversible:

   ```
   curl -X PUT -H "Authorization: Bearer $TOKEN" -H "Accept: application/vnd.github+json" \
     https://api.github.com/repos/NxEG/<repo>/pages -d '{"build_type":"legacy"}'
   ```

   Confirm with `GET /repos/NxEG/<repo>/pages` that `build_type` is `legacy` and the branch
   and path are what they were (`main` + `/` for SeoCraft, `main` + `/docs` for YES999).
   Push a trivial commit to trigger a build if the site does not move within a few minutes.
4. **While publishing is on the branch, the gate is open.** Nothing can stand between a
   commit and the live site there. So in that window: no price page or package comparison
   is pushed at all, and the same is true for a product-price claim on YES999. Everything
   else publishes normally. Say so in the daily report until the workflow is back.
5. **Put it back the same day:** fix the workflow, switch `build_type` back to `workflow`,
   run it once, and confirm `scripts/check_deploy.py` prints `OK: the live page is main`.
   Leaving it on the branch is not a resting state; it is the hole this was built to close.

The cost of step 3 is exactly the hole, which is why it is written down as a bridge with a
time limit and a freeze, not as a fallback that is fine to stay on.

## A new blog page is not published until it is in articles.xml

A page that is live but missing from every sitemap is a page nobody finds. The guards read the sitemap and check that the URLs inside it resolve; they do not read the site and check that every live page is inside a sitemap, so a missing entry passes every check quietly.

On 24 December 2026 `blog/adhkar-nawm.html` went live, was linked from `blog.html`, and was not in `articles.xml`: the unit build wrote the entry into the working tree, the publish commit did not carry it, and nothing failed. It was found by hand.

The rule: after every publish, read the live `articles.xml` and confirm the new page's exact URL is there with the publish date, then confirm `git status` is clean. `python3 scripts/sync_blog_sitemap.py` is idempotent and prints the entry count, so run it and compare the count before and after. Do not treat a `content: publish batch` commit as proof that the sitemap moved with it.

## Pages that are not in any sitemap, and why

The guard now builds the real page list from the site's HTML and fails when a page exists in
no sitemap, so every exception has to be named here rather than remembered:

| page | why it is not advertised |
|---|---|
| `prayer-times-monthly-pdf.html` | the retired duplicate of the monthly calendar hub; the sitemap must never list it |
| `tools/covers/p-*.html` (19 files) | print covers rendered into the PDFs, not pages a visitor navigates to |

Not pages at all, so they are skipped before the comparison: pages carrying `noindex`,
redirect stubs (`<meta http-equiv="refresh">`), `404*`, files starting with `_` (partials), and
Google verification files (`google<hex>.html`).

Coverage on 24 Dec 2026: Prayer 100% (21/21 · 86/86 · 73/73 · 28/28) · asafractions 100%
(534/534) · YES999 100% (183/183) · SeoCraft 100% (95/95) · qannas 84% (128/152).

## Submitting a URL for indexing, when the interface changes under you

The Search Console URL Inspection flow is not a stable API and it moved on 24 Dec 2026. What
works, in order:

1. Open the property, type the URL into the inspect box.
2. **Click the URL in the autocomplete list under the box.** Clicking the search button
   submits but leaves the result panel empty - no verdict, no button - which looks like the
   page being broken. This one step cost a day of quota on 23 Dec 2026.
3. Some properties (qannas) run a live test first, ~90 seconds. Wait for the verdict line and
   the "طلب الفهرسة" button; polling for it is right, guessing a fixed sleep is not.
4. Request indexing, then read the confirmation ("تم طلب الفهرسة" or "قوائم انتظار الزحف").

The request button is not exposed as `role=button` on every property, which is why a script
that only looks for a button misses it. When that happens, the honest move is to record the
URL as unsubmitted and carry it to the next day rather than click around inside a daily quota.

## The imsakiyya pages and the hub table are generated, not edited

`scripts/build_imsakiya_1448.py` owns three things on this site, and a hand edit to any of
them is overwritten by the next run:

- `ramadan-imsakiya-<slug>.html`, the 28 city pages, including the numbers table (fasting
  length, day length on the first and last day, how much the day grows, the difference from
  Riyadh). A city's own photo goes into the Article as `image`; Bish has none and falls back
  to the Ramadan cover.
- `downloads/imsakiyat-ramadan-1448-<slug>-a4.pdf` and `-mobile.pdf`, one pair per city.
- The all-cities table inside `ramadan-imsakiya.html`, between `<!--ALL-CITIES:START-->` and
  `<!--ALL-CITIES:END-->`: one row per city with the first day's imsak and maghrib and both
  PDFs. It is rewritten only when it differs, and when it does differ the hub's own
  `dateModified` and `<time>` move with it, and so does its one `lastmod` in `articles.xml`,
  because the sitemap guard compares the two.

Run `SKIP_PDF=1 python3 scripts/build_imsakiya_1448.py` to rebuild the pages and the table
without re-rendering 146 PDFs through headless Chrome.

What this cost once: the first regeneration silently dropped `image` from every Article
node, because that property had been added to the pages by hand in the structured-data pass
and the generator did not know about it. `check_structured_data.py` caught it on one page
(`ramadan-imsakiya-bish.html: Article is missing image`). Any property added to these pages
by a later pass has to be added to the generator in the same commit, or the next run removes it.

## Baselines live in the repo, not in /tmp

**أى خط أساس بيتبنى عليه قرار لازم يتخزّن فى الريبو، مش فى `/tmp`. `/tmp` بيتمسح، والرقم اللى بيتمسح بياخد القرار معاه.**

Written 26 Dec 2026, the third time the same family of fault cost a decision: state that lived
only in memory, a guard that skipped itself, and a number in `/tmp`. All three are temporary
things a permanent judgement was built on.

The case: a five-page title test on 12 Dec 2026 had its baseline captured in
`/tmp/title_baseline.json`. On the day the verdict was due the file was gone, and the
comparison had to be rebuilt from Search Console in three windows instead. A rebuilt
comparison says direction, not a precise delta, and the report has to say so.

## A copy of a live thing needs a generator or a match check

**أى نسخة من حاجة حيّة لازم يكون ليها مولد أو فحص تطابق. النسخة اللى بتتكتب بالإيد بتبلى فى صمت، والبلاء بيبان بعد أسبوع مش فى نفس اليوم.**

Written 26 Dec 2026. `sitemap-external.xml` was written by hand and matched the live YES999
sitemap by luck: the eight pages published that morning happened to land before the file was
built. The next publish would have left it stale with nothing to notice.

Closed 26 Dec 2026, the same day. The file listed YES999's URLs on our own domain so one
sitemap could cover every site we run. Search Console refuses that outright: registering it
under another host returns **«عنوان خريطة الموقع غير صالح»**, because a sitemap must sit on the
property's own host. `sitemap-external.xml` and its workflow are removed; nothing points at
them any more.

`scripts/external_sitemap.py` stays as the tool for this shape of file (`--write` builds it
from the live source, `--check` fails and names every URL missing or extra). It is not
scheduled: a tool that runs daily on a file nobody can register is work for nothing, and the
day it breaks it raises a false alarm. A count that differs is not a finding; the URL that
differs is.

## Deindexing: leave the sitemap entry, remove the registration

**إخفاء صفحة من نتائج البحث: `noindex` هو اللى بيشيلها، والسايتماب اللى بيوصّلها هو الطريق اللى جوجل بيشوفه بيه.**

Written 26 Dec 2026, on `yt-channel-plan-k7q4x`. The page carried
`<meta name=robots content="noindex,nofollow">` from the day it was written, and it was still
listed in the root sitemap index. The fix was to remove its registration from the root index
and from `robots.txt`, and to list it in `noindex-sites.txt` — **not** to empty its own
sitemap.

Two things that are easy to get backwards:

- **`Disallow` in `robots.txt` prevents deindexing.** A blocked page is never fetched, so the
  `noindex` is never read, and the copy already in the index stays. Serve `noindex` and let
  the crawler in.
- **An unregistered sitemap that still lists the page helps.** Google visits the page, reads
  the `noindex`, and drops it. Removing the `loc` as well can mean the page is never visited
  again and the old copy stays in the results.

So the order is: `noindex` in the page, page still 200, page still listed in its own sitemap,
registration removed from the root index and `robots.txt`, name added to `noindex-sites.txt`.

## A number from a tool carries what the tool can and cannot see

**كل رقم بيطلع من أداة لازم يبقى معاه «الأداة دى بتشوف إيه ومش بتشوف إيه».**

Written 26 Dec 2026, from the lastmod audit. The checker looked for JSON-LD `dateModified`,
`article:modified_time` and `<time datetime>`. Two pages on `kanz-express` state their date in
a visible line instead, so the checker counted them as unsupported when they are supported.
Reported as "9,259 unbacked by my measurement", named the two pages, and said why — the number
is only usable with that sentence attached. A count with no statement of its blind spot reads
as a fact about the site when it is a fact about the tool.

## The cron is not a guarantee; the check is

**الكرون مش ضمان — الويك هو الضمان، والكرون بيسرّع بس. أى مسار يومى لازم يكون عنده فحص بيسأل: اشتغلت النهاردة ولا لأ؟ وده يهم لما الكرون هو اللى بينشر: لو البناء على push، غياب الكرون بيوقف فحص مش نشر.**

Measured 27 Dec 2026 over 14 days. GitHub's scheduler fires late, sometimes not at all: the
prayer nightly lands 3-4 hours after its cron (median 04:45 Riyadh, worst 05:52), and on
22 Dec the qannas-books run due at 00:10Z never happened at all (4h46m late, then nothing).
Schedule runs in that window, per repo: Prayer-times 26, SeoCraft 12, yes999-coupons 5,
asafractions 3, qannas-aljadeed 2, nxeg.github.io 2.

A scheduled workflow is only as good as the question asked about it afterwards. So every
daily path needs one of these, named in its own repository:

- a second trigger that is not the cron (a push, a `repository_dispatch` from another job, or
  a dispatch another agent calls on a clock), or
- a check that reads the last successful run and fails when today has none.
