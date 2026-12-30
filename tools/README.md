# Prayer build toolchain

Everything needed to rebuild a Prayer PDF unit and its page, kept outside /tmp so it survives a reset.

## Files
- `unit.py` — generic PDF-unit builder: `build(S)` writes the PDF, cover jpg, thumb webp, the download page, the blog card, the articles.xml entry and the in-link. Set `TODAY` at the top to the publish date before a run.
- `specs/u*.py` — one spec per unit (`u13` marriage adhkar … `u18` qunut). Each file holds the page text, items with their takhrij, FAQ, sources and links, then calls `build(S)`.
- `pagegen.py` — `add_card`, `add_xml`, `add_inlink`. A card for an existing slug is refreshed in place, never duplicated.
- `secret_scan.sh` — pre-push secret scan: credential patterns over every tracked file, plus the repo's own
  remote token searched across the tree and all history. `pray_push.sh` runs it; the local hook is
  `.githooks/pre-push` (`git config core.hooksPath .githooks`, once per clone). **A green scan from a fresh
  clone is not proof that the token is absent** — the value pass is skipped when the remote URL carries no
  token, and it now says so loudly. **The scan reads itself:** a credential shape written into a comment or a
  test is a hit, so assemble fixtures at runtime. Held by `tests/secret_scan_cases.py` (9 cases).
- `pray_push.sh` — pre-push guard: refuses cities.xml/ramadan-1448.xml changes, allows only blog.html's lastmod to move in sitemap.xml, refuses URL loss in articles.xml, runs `scripts/check_sitemaps.py`. Run it with `PRAYER_REPO=/path/to/prayer`.
- `price_check.py` — pre-publish gate for price tables (not used by Prayer; used by SeoCraft).
- `covers/` — cover generators (`gen.py`, `mk.py`) (`gen.py` is the shared one; `gen9.py`–`gen11.py` add SeoCraft illustrations, `mk.py` renders a Prayer cover from a spec).

## The rule this toolchain lives by

**A build must be able to reproduce what is published. If it cannot, the published file is the
source and the build is decoration.** Every page and every PDF here comes out of a spec, so a
correction made by hand in `blog/*.html` survives only until the next build - and on 27 Dec 2026
exactly that happened: a hand-added promo line was dropped by a rebuild and nothing noticed,
because nothing asked. `scripts/check_build_reproduces.py` now asks, for the page (byte for byte)
and for the sheet (text and page count - Chrome stamps a creation time, so bytes would be a
question about the clock). It runs nightly and on any push that touches this directory.

Two hand-added lines on `adhkar-musiba` were the first things it found. Both are in the spec now:
one through the general `inpage_links` field, one through `whatsin`.

## Before you believe a number, check the tool reads what it names

Three times on 27 Dec 2026 a guard reported a confident number while measuring something else:
a base commit that compared a commit with itself, a scope pattern missing one currency word, and
a build check reading a stale FETCH_HEAD so it compared the build against a branch where the
output does not exist (140 "drifted" files, in a repo where nothing had drifted).

The rule: a check must print the counts that prove it saw the thing it claims to see - built,
published, identical, and the rest - not just the failing total. One number with no denominator
is a claim, not a measurement.

## Run a unit
```
cd /path/to/prayer
python3 /path/to/build-prayer/specs/u18.py
PRAYER_REPO=$PWD /path/to/build-prayer/pray_push.sh
git push
```

## Install the push gate (once per clone)
```
git config core.hooksPath .githooks
```
GitHub Pages publishes this repo from branch `main` (legacy build), so a push is a deploy:
the build check has to run before it, and `.githooks/pre-push` is where. It checks only a
push that touches `blog/`, `tools/` or the check itself, and a machine that cannot build
(no Pillow, no poppler) passes with a warning rather than blocking on its own missing tool.
A red that is a known false alarm is published with its reason written down:
`PRAYER_ALLOW_BUILD_DRIFT="<why>" git push`.

On 27 Dec 2026 `git config --show-origin core.hooksPath` answered `command line: /dev/null`: this
environment injects `GIT_CONFIG_PARAMETERS=core.hookspath=/dev/null`, and a command-line
setting beats the repo's own config. So the hook cannot fire there at all, whatever the clone
says. If a hook seems not to fire, run that command first: `command line` means something
outside the repo turned hooks off, `file:.git/config` means the clone never installed them.

## Paths (environment driven)
Nothing is hardcoded to /tmp any more. Run from the site checkout:

```
export PRAYER_REPO=$PWD                      # site checkout (default: current directory)
export PRAYER_COVERS=$PWD/tools/covers       # cover generators (default: tools/covers)
export PRAYER_WORK=$PWD/tools/work           # scratch dir for the PDF and cover PNG
python3 tools/specs/u18.py
PRAYER_REPO=$PWD tools/pray_push.sh
```

For SeoCraft covers, `SEOCRAFT_REPO` points at that checkout (default `/tmp/sites/seocraft`).

## Removing a URL from sitemap.xml on purpose
The guard refuses any change to sitemap.xml other than blog.html's lastmod, so a real
removal (for example a URL that must move to another sitemap) needs an explicit,
logged flag:

```
PRAYER_SITEMAP_REMOVE=https://prayertimessaudi.com/<page>.html \
PRAYER_SITEMAP_REMOVE_BY="content-writer/prayer" \
PRAYER_SITEMAP_REMOVE_REASON="what is removed and why (20+ chars)" \
PRAYER_REPO=$PWD tools/pray_push.sh
```

The guard refuses the flag if the reason or the identity (`PRAYER_SITEMAP_REMOVE_BY`,
no default) is missing, or if it names a URL that is not actually being removed, appends one line per removal (UTC time, committer email, URL,
reason) to `tools/sitemap-removals.log` and stages that file for the same commit.
Additions are checked too: a URL added to sitemap.xml must point to a page that exists
in the repo and is not `noindex`.
