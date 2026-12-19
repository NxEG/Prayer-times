# Prayer build toolchain

Everything needed to rebuild a Prayer PDF unit and its page, kept outside /tmp so it survives a reset.

## Files
- `unit.py` — generic PDF-unit builder: `build(S)` writes the PDF, cover jpg, thumb webp, the download page, the blog card, the articles.xml entry and the in-link. Set `TODAY` at the top to the publish date before a run.
- `specs/u*.py` — one spec per unit (`u13` marriage adhkar … `u18` qunut). Each file holds the page text, items with their takhrij, FAQ, sources and links, then calls `build(S)`.
- `pagegen.py` — `add_card`, `add_xml`, `add_inlink`. A card for an existing slug is refreshed in place, never duplicated.
- `pray_push.sh` — pre-push guard: refuses cities.xml/ramadan-1448.xml changes, allows only blog.html's lastmod to move in sitemap.xml, refuses URL loss in articles.xml, runs `scripts/check_sitemaps.py`. Run it with `PRAYER_REPO=/path/to/prayer`.
- `price_check.py` — pre-publish gate for price tables (not used by Prayer; used by SeoCraft).
- `covers/` — cover generators (`gen.py` is the shared one; `gen9.py`–`gen11.py` add SeoCraft illustrations, `mk.py` renders a Prayer cover from a spec).

## Run a unit
```
cd /path/to/prayer
python3 /path/to/build-prayer/specs/u18.py
PRAYER_REPO=$PWD /path/to/build-prayer/pray_push.sh
git push
```

## Paths the scripts expect
The scripts still use the original absolute paths (`/tmp/build4`, `/tmp/covers`, `/tmp/sites/prayer`). If those move, edit the `sys.path.insert` line at the top of a spec and the covers path in `unit.py`.
