# Specs archived on 24 December 2026

Three pairs of specs declared the same slug. The older copy of each had no `date_published`,
so building from it would have rewritten a live page with older content and an older date,
and no guard would have complained. The newer copy stays; the older one is kept in
`tools/specs/_archive/` because the links it injected into live pages are still tracked by
`scripts/check_inlinks.py`.

| slug | kept | archived | why the older one went |
|---|---|---|---|
| `adhkar-taam-sharab` | `u36.py` (published 2026-12-23) | `u1.py` | older generation, no `date_published`; its in-link into `blog/salah-adhkar.html` is still tracked |
| `adhkar-kusuf-hilal` | `u35.py` (published 2026-12-22) | `u11.py` | older generation, no `date_published`; it declared the same injection as `u35` (same page, same link) so the duplicate row was dropped |
| `adhkar-itas` | `u38.py` (published 2026-12-24) | `u31.py` (published 2026-12-16) | two generations of the same page; `u38` carries the current text and the «ما لا يصح» section |

`scripts/check_specs.py` now fails the publish if two specs in `tools/specs/` share a slug, or
if a spec has no `date_published`.
