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
import difflib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP = {".git", "__pycache__", "work"}

# The build needs these and a runner does not ship them. On 27 Dec 2026 the first CI run of
# this guard reported "35 of 35 unit(s) cannot be rebuilt from their spec" when every one of
# them said `ModuleNotFoundError: No module named 'PIL'`: the machine could not build, and
# the message read as 35 broken pages. A guard that cries wolf every night gets ignored, so
# a missing tool is its own answer here, with its own exit code (3), and never counts as a
# page that failed to reproduce.
NEEDED_MODULES = [("PIL", "python3 -m pip install pillow")]
NEEDED_TOOLS = [("pdftotext", "apt-get install poppler-utils"),
                ("pdfinfo", "apt-get install poppler-utils")]
ENV_ERROR = re.compile(r"ModuleNotFoundError|ImportError|command not found|No such file or directory")


def environment_gaps():
    gaps = []
    for module, fix in NEEDED_MODULES:
        try:
            __import__(module)
        except ImportError:
            gaps.append("%s missing (fix: %s)" % (module, fix))
    for tool, fix in NEEDED_TOOLS:
        if shutil.which(tool) is None:
            gaps.append("%s missing (fix: %s)" % (tool, fix))
    return gaps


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


DIFF_LINES = 20


def pdf_numbers(path):
    if not os.path.exists(path):
        return "missing"
    return "%d pages, %d bytes" % (pdf_pages(path), os.path.getsize(path))


def print_html_diff(published, built):
    """Print the first DIFF_LINES lines of the real diff and how many lines differ.

    A guard that says "not what the spec builds" and nothing else cannot be acted on:
    on 30 Dec 2026 masjid-dua failed with three lines of output, and nothing in them
    said whether the difference was a date, an injected link or a page count baked
    into the page. The comparison already knows the answer; it has to say it.
    """
    a = open(published, encoding="utf-8", errors="replace").read().splitlines()
    b = open(built, encoding="utf-8", errors="replace").read().splitlines()
    d = list(difflib.unified_diff(a, b, "published", "built", lineterm="", n=1))
    changed = sum(1 for l in d if (l[:1] in "+-") and not l.startswith(("+++", "---")))
    print("  %d line(s) differ" % changed)
    if not d:
        print("  the bytes differ but no line differs (trailing newline or encoding)")
        return
    for l in d[:DIFF_LINES]:
        print("  " + l)
    if len(d) > DIFF_LINES:
        print("  ... %d more diff line(s)" % (len(d) - DIFF_LINES))


def check(slugs):
    tmp = tempfile.mkdtemp(prefix="prayer-build-")
    repo = os.path.join(tmp, "repo")
    os.makedirs(repo)
    copy_repo(repo)
    work = os.path.join(tmp, "work")
    os.makedirs(work)
    # Run the copy's spec, not this checkout's: tools/unit.py resolves its covers directory
    # from __file__, so a spec executed from the original tree wrote tools/covers/*.html back
    # into the working tree the guard was supposed to leave alone. On 27 Dec 2026 a clean
    # `git status`, one guard run on a single unit, and ` M tools/covers/p-adhkar-musiba.html`
    # was the proof.
    env = dict(os.environ, PRAYER_REPO=repo, PRAYER_WORK=work,
               PRAYER_COVERS=os.path.join(repo, "tools", "covers"))
    # Replay the clock the published build used. A spec that carries no date_published falls
    # back to the build clock, so without this the check compares today's build with a page
    # written on another day and calls a correct page broken.
    try:
        with open(os.path.join(ROOT, "data", "build_now.json"), encoding="utf-8") as fh:
            env["BUILD_NOW"] = json.load(fh)["today"]
    except (OSError, KeyError, ValueError) as e:
        # Fail closed: without the recorded clock this check compares today's build with a
        # page written on another day, which is the bug it was written to avoid.
        print("FAIL: data/build_now.json is missing or unreadable (%s) — rebuild one unit "
              "without BUILD_NOW to write it, and commit it" % e)
        return 1
    bad, ok = [], 0
    env_bad = []
    # the build pipeline is the spec AND the in-link injection: a page that another unit
    # links to is written by its spec and then has that link injected. Comparing the spec
    # output alone reported every page that received a link today as "not what the spec
    # builds". On 28 Dec 2026 that was adhkar-mawlud and ruqya-sharia.
    def inject():
        r = subprocess.run([sys.executable, os.path.join(repo, "scripts", "inject_inlinks.py"),
                            "--all"], cwd=repo, env=env, capture_output=True, text=True)
        return r.returncode == 0
    print("unit | pages | bytes   (what this machine builds)")
    for slug, spec in slugs:
        run_spec = os.path.join(repo, os.path.relpath(spec, ROOT))
        if not os.path.exists(run_spec):
            run_spec = spec
        r = subprocess.run([sys.executable, run_spec], cwd=repo, env=env,
                           capture_output=True, text=True)
        if r.returncode != 0:
            tail = (r.stdout + r.stderr).strip().splitlines()[-1][:160]
            if ENV_ERROR.search(tail):
                env_bad.append((slug, tail))
            else:
                bad.append((slug, "the spec does not build: " + tail))
            continue
        inject()
        # Print the numbers every unit builds to, not only when one fails. The PDF is
        # rendered by Chrome and paginated by a font, and on 30 Dec 2026 the same content
        # took 150s, 145s and 827s on three runs - so the build itself is the thing that
        # moves. 51 lines of slug|pages|bytes make two runs comparable without waiting for
        # one of them to fail first.
        _bpdf = os.path.join(repo, "blog", "files", slug + ".pdf")
        print("  %s | %s | %s" % (slug,
                                  pdf_pages(_bpdf) if os.path.exists(_bpdf) else "-",
                                  os.path.getsize(_bpdf) if os.path.exists(_bpdf) else "-"))
        published = os.path.join(ROOT, "blog", slug + ".html")
        built = os.path.join(repo, "blog", slug + ".html")
        if not os.path.exists(built):
            bad.append((slug, "the build produced no page"))
            continue
        if open(published, "rb").read() != open(built, "rb").read():
            bad.append((slug, "blog/%s.html is not what the spec builds" % slug))
            print_html_diff(published, built)
            pub_pdf0 = os.path.join(ROOT, "blog", "files", slug + ".pdf")
            new_pdf0 = os.path.join(repo, "blog", "files", slug + ".pdf")
            print("  pdf published: %s | built: %s"
                  % (pdf_numbers(pub_pdf0), pdf_numbers(new_pdf0)))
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
    return ok, bad, env_bad


def changed_slugs():
    """Slugs of the units whose page or sheet changed against the base commit."""
    base = os.environ.get("BASE_REF") or "origin/main"
    r = subprocess.run(["git", "-C", ROOT, "diff", "--name-only", base, "--", "blog", "blog/files"],
                       capture_output=True, text=True)
    files = r.stdout.split()
    out = set()
    for f in files:
        m = re.match(r"blog/(?:files/)?([a-z0-9-]+)\.(?:html|pdf)$", f)
        if m:
            out.add(m.group(1))
    known = {s for s, _ in specs()}
    return sorted(out & known)


def main():
    gaps = environment_gaps()
    if gaps:
        for g in gaps:
            print("ENVIRONMENT: %s" % g)
        print("the build cannot run on this machine, so nothing was compared")
        return 3
    want = sys.argv[1:]
    if want == ["--changed"]:
        # Rebuild only the units this commit touches, twice, and compare those. Building the
        # whole site twice takes minutes; on 28 Dec 2026 that overran the caller's timeout and
        # the push went out with the guard never finishing, which is the same as not running
        # it. The changed pages are the ones this commit can break; the whole site stays a
        # nightly job.
        want = changed_slugs()
        if not want:
            print("reproduce: no unit changed in this commit, nothing to rebuild")
            return 0
        print("reproduce: %d unit(s) changed in this commit: %s" % (len(want), ", ".join(sorted(want))))
    all_specs = specs()
    if want:
        all_specs = [(s, p) for s, p in all_specs if s in want]
        missing = set(want) - {s for s, _ in all_specs}
        if missing:
            print("no spec for: %s" % ", ".join(sorted(missing)))
            return 2
    ok, bad, env_bad = check(all_specs)
    for slug, why in env_bad:
        print("ENVIRONMENT %s: %s" % (slug, why))
    for slug, why in bad:
        print("FAIL %s: %s" % (slug, why))
    if env_bad:
        print("%d of %d unit(s) could not be built on this machine: a tool the build needs is "
              "missing, not a page that failed to reproduce" % (len(env_bad), ok + len(bad) + len(env_bad)))
        return 3
    if bad:
        print("%d of %d unit(s) cannot be rebuilt from their spec" % (len(bad), ok + len(bad)))
        return 1
    print("every unit rebuilds to what is published: %d unit(s), page and sheet" % ok)
    return 0


if __name__ == "__main__":
    sys.exit(main())
