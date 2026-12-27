#!/usr/bin/env python3
"""Fill date_modified in every spec from the published page's own dateModified."""
import os
import re
import sys

ROOT = "/home/sandbox/pt-clean"
SPECS = os.path.join(ROOT, "tools", "specs")

rows = []
for name in sorted(f for f in os.listdir(SPECS) if f.endswith(".py") and not f.startswith("_")):
    path = os.path.join(SPECS, name)
    text = open(path, encoding="utf-8").read()
    m = re.search(r'["\']slug["\']\s*:\s*["\']([^"\']+)', text)
    slug = m.group(1) if m else None
    page = os.path.join(ROOT, "blog", slug + ".html") if slug else None
    dm = None
    if page and os.path.exists(page):
        mm = re.search(r'"dateModified"\s*:\s*"(\d{4}-\d{2}-\d{2})"', open(page, encoding="utf-8").read())
        dm = mm.group(1) if mm else None
    rows.append((name, slug, dm, bool(re.search(r'["\']date_modified["\']', text))))

missing = [r for r in rows if not r[2]]
for r in rows:
    print("%-8s %-26s dm=%-12s has=%s" % r)
print("total %d, missing dm %d, already has %d" % (len(rows), len(missing), sum(1 for r in rows if r[3])))
if missing:
    sys.exit("cannot fill: no published dateModified for %s" % missing)

if "--write" in sys.argv:
    changed = 0
    for name, slug, dm, has in rows:
        if has:
            continue
        path = os.path.join(SPECS, name)
        text = open(path, encoding="utf-8").read()
        # insert right after the date_published line, keeping the file's own indentation.
        # Some specs start the dict on the same line (`S = {'date_published': ...`), so the
        # anchor is the line, not the line start.
        lines = text.splitlines(True)
        out = []
        done = False
        for line in lines:
            out.append(line)
            if done or not re.search(r'["\']date_published["\']\s*:', line):
                continue
            lead = re.match(r'\s*', line).group(0)
            if line.lstrip().startswith("S = "):
                lead = " "
            out.append('%s"date_modified": "%s",\n' % (lead, dm))
            done = True
        if not done:
            sys.exit("%s has no date_published line to anchor on" % name)
        open(path, "w", encoding="utf-8").write("".join(out))
        changed += 1
    print("wrote date_modified into %d spec(s)" % changed)
