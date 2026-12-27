#!/usr/bin/env python3
"""Verify: every spec's date_modified equals its published page's dateModified."""
import os
import re

ROOT = "/home/sandbox/pt-clean"
SPECS = os.path.join(ROOT, "tools", "specs")
bad = []
for name in sorted(f for f in os.listdir(SPECS) if f.endswith(".py") and not f.startswith("_")):
    text = open(os.path.join(SPECS, name), encoding="utf-8").read()
    slug = re.search(r'["\']slug["\']\s*:\s*["\']([^"\']+)', text).group(1)
    spec_dm = re.search(r'["\']date_modified["\']\s*:\s*["\']([^"\']+)', text)
    page = os.path.join(ROOT, "blog", slug + ".html")
    if not os.path.exists(page):
        bad.append((name, slug, "no page", spec_dm.group(1) if spec_dm else None))
        continue
    html = open(page, encoding="utf-8").read()
    m = re.search(r'"dateModified"\s*:\s*"(\d{4}-\d{2}-\d{2})"', html)
    page_dm = m.group(1) if m else None
    spec_val = spec_dm.group(1) if spec_dm else None
    if spec_val != page_dm:
        bad.append((name, slug, page_dm, spec_val))
print("checked %d specs, %d disagree" % (len(os.listdir(SPECS)) - 0, len(bad)))
for row in bad:
    print("MISMATCH %-8s %-26s page=%-12s spec=%s" % row)
