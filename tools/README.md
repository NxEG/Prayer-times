# Prayer build toolchain

Everything needed to rebuild a Prayer PDF unit and its page, kept outside /tmp so it survives a reset.

## Files
- `unit.py` — generic PDF-unit builder: `build(S)` writes the PDF, cover jpg, thumb webp, the download page, the blog card, the articles.xml entry and the in-link. Set `TODAY` at the top to the publish date before a run.
- `specs/u*.py` — one spec per unit (`u13` marriage adhkar … `u18` qunut). Each file holds the page text, items with their takhrij, FAQ, sources and links, then calls `build(S)`.
- `pagegen.py` — `add_card`, `add_xml`, `add_inlink`. A card for an existing slug is refreshed in place, never duplicated.
- `pray_push.sh` — pre-push guard: refuses cities.xml/ramadan-1448.xml changes, allows only blog.html's lastmod to move in sitemap.xml, refuses URL loss in articles.xml, runs `scripts/check_sitemaps.py`. Run it with `PRAYER_REPO=/path/to/prayer`.
- `price_check.py` — pre-publish gate for price tables (not used by Prayer; used by SeoCraft).
- `covers/` — cover generators (`gen.py`, `mk.py`) (`gen.py` is the shared one; `gen9.py`–`gen11.py` add SeoCraft illustrations, `mk.py` renders a Prayer cover from a spec).

## Run a unit
```
cd /path/to/prayer
python3 /path/to/build-prayer/specs/u18.py
PRAYER_REPO=$PWD /path/to/build-prayer/pray_push.sh
git push
```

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
