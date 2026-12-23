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
