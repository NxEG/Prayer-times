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

## Blind spots, on purpose

1. **Changes outside HTML are not content changes.** CSS, JS, images, `robots.txt` and redirects can change how a page looks or behaves without moving its `dateModified`. That follows the rule that the date means the page's own visible text changed. A page that only *looks* different has not changed its content.
2. **Two points, not a history.** The guards compare the working tree against `origin/main`. An edit made and reverted between two runs leaves no trace, and that is accepted: the alternative is storing every intermediate state.
3. **A page removed from both the site and the sitemap in the same commit is only a warning.** Deletion is sometimes correct. The warning exists so a person sees it, not so a job fails.
4. **Pages with no `dateModified` are outside the freshness question.** SeoCraft has four such pages (404, paysky, paysky2, seox) with no content JSON-LD block to carry a date; an invented date would be worse than none. Any page that gains a date joins the guard.
5. **The guard only runs where a workflow calls it.** A site with no workflow has no guard, which is exactly how the 22 Dec incident happened in SeoCraft while Prayer was already covered.
