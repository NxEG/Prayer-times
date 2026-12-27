#!/usr/bin/env python3
"""A build from the spec must reproduce the published page, or fail.

Every page and every PDF on this site is generated from tools/specs/uNN.py through
tools/unit.py. On 27 Dec 2026 a promo line on blog/adhkar-musiba.html was hand-written, a
rebuild dropped it, and nothing noticed: there was no check anywhere that asked whether the
published page can be produced from its source. A page that cannot be rebuilt is a page whose
source is a decoration.

So: build the unit again in a throwaway copy of the repo and compare the result to what is
committed.

  * the HTML must match byte for byte;
  * the PDF must carry the same text and the same page count. Not the same bytes: Chrome
    stamps a creation time into every file, so byte equality is a question about the clock,
    not about the sheet. The text is what the reader gets, and it is what was wrong on
    27 Dec 2026.

    python3 scripts/check_build_reproduces.py                # every unit
    python3 scripts/check_build_reproduces.py adhkar-musiba  # one unit
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP = {".git", "__pycache__", "work"}


def specs():
    out = []
    for name in sorted(os.listdir(os.path.join(ROOT, "tools", "specs"))):
        if not name.endswith(".py") or name.startswith("_"):
            continue
        path = os.path.join(ROOT, "tools", "specs", name)
        text = open(path, encoding="utf-8").read()
        m = re.search(r"['\"]slug['\"]\s*:\s*['\"]([^'\"]+)['\"]", text)
        if m:
            out.append((m.group(1), path))
    return out


def copy_repo(dst):
    for name in os.listdir(ROOT):
        if name in SKIP:
            continue
        src = os.path.join(ROOT, name)
        if os.path.isdir(src):
            shutil.copytree(src, os.path.join(dst, name), symlinks=True)
        else:
            shutil.copy2(src, os.path.join(dst, name))


def pdf_text(path):
    r = subprocess.run(["pdftotext", path, "-"], capture_output=True, text=True)
    return r.stdout


def pdf_pages(path):
    r = subprocess.run(["pdfinfo", path], capture_output=True, text=True)
    m = re.search(r"^Pages:\s+(\d+)", r.stdout, re.M)
    return int(m.group(1)) if m else -1


def check(slugs):
    tmp = tempfile.mkdtemp(prefix="prayer-build-")
    repo = os.path.join(tmp, "repo")
    os.makedirs(repo)
    copy_repo(repo)
    work = os.path.join(tmp, "work")
    os.makedirs(work)
    env = dict(os.environ, PRAYER_REPO=repo, PRAYER_WORK=work)
    bad, ok = [], 0
    for slug, spec in slugs:
        r = subprocess.run([sys.executable, spec], cwd=repo, env=env,
                           capture_output=True, text=True)
        if r.returncode != 0:
            bad.append((slug, "the spec does not build: " + (r.stdout + r.stderr).strip().splitlines()[-1][:160]))
            continue
        published = os.path.join(ROOT, "blog", slug + ".html")
        built = os.path.join(repo, "blog", slug + ".html")
        if not os.path.exists(built):
            bad.append((slug, "the build produced no page"))
            continue
        if open(published, "rb").read() != open(built, "rb").read():
            bad.append((slug, "blog/%s.html is not what the spec builds" % slug))
            continue
        pub_pdf = os.path.join(ROOT, "blog", "files", slug + ".pdf")
        new_pdf = os.path.join(repo, "blog", "files", slug + ".pdf")
        if os.path.exists(pub_pdf):
            if not os.path.exists(new_pdf):
                bad.append((slug, "the build produced no PDF"))
                continue
            if pdf_pages(pub_pdf) != pdf_pages(new_pdf):
                bad.append((slug, "blog/files/%s.pdf: %d pages published, %d built"
                            % (slug, pdf_pages(pub_pdf), pdf_pages(new_pdf))))
                continue
            if pdf_text(pub_pdf) != pdf_text(new_pdf):
                bad.append((slug, "blog/files/%s.pdf: the text is not what the spec builds" % slug))
                continue
        ok += 1
    shutil.rmtree(tmp, ignore_errors=True)
    return ok, bad


def main():
    want = sys.argv[1:]
    all_specs = specs()
    if want:
        all_specs = [(s, p) for s, p in all_specs if s in want]
        missing = set(want) - {s for s, _ in all_specs}
        if missing:
            print("no spec for: %s" % ", ".join(sorted(missing)))
            return 2
    ok, bad = check(all_specs)
    for slug, why in bad:
        print("FAIL %s: %s" % (slug, why))
    if bad:
        print("%d of %d unit(s) cannot be rebuilt from their spec" % (len(bad), ok + len(bad)))
        return 1
    print("every unit rebuilds to what is published: %d unit(s), page and sheet" % ok)
    return 0


if __name__ == "__main__":
    sys.exit(main())
