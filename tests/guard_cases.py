#!/usr/bin/env python3
"""Prove check_structured_data.py can fail, not only pass.

A guard that has never been shown to fail is not a guard: on 22 Dec 2026 the
structured-data checker reported "clean" on 211 pages while its node walker never
looked inside property values, so a reference nested one level down was invisible.

Every case below takes a real page, breaks exactly one thing, and requires the
checker to exit non-zero; the last case restores the page and requires exit 0.
Run: python3 tests/guard_cases.py
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHECKER = os.path.join(ROOT, 'scripts', 'check_structured_data.py')
PAGE = os.path.join(ROOT, 'blog', 'ruku-adhkar.html')
BLOCK = re.compile(r'(?s)<script type="application/ld\+json">(.*?)</script>')


def run(path):
    p = subprocess.run([sys.executable, CHECKER, path], cwd=ROOT,
                       capture_output=True, text=True)
    return p.returncode, (p.stdout + p.stderr)


def faq_block(src):
    for b in BLOCK.findall(src):
        try:
            o = json.loads(b)
        except Exception:
            continue
        if o.get('@type') == 'FAQPage':
            return b, o
    return None, None


def article_block(src):
    for b in BLOCK.findall(src):
        try:
            o = json.loads(b)
        except Exception:
            continue
        if o.get('@type') in ('Article', 'BlogPosting'):
            return b, o
    return None, None


def org_block(src):
    for b in BLOCK.findall(src):
        try:
            o = json.loads(b)
        except Exception:
            continue
        if o.get('@type') == 'Organization' and str(o.get('@id', '')).endswith('#org'):
            return b, o
    return None, None


def main():
    src = open(PAGE, encoding='utf-8').read()
    cases = []

    def case(name, mutate, expect_fail=True):
        cases.append((name, mutate, expect_fail))

    def drop_org(s):
        b, _ = org_block(s)
        return s.replace(b, '{"@context":"https://schema.org","@type":"Organization",'
                            '"@id":"https://prayertimessaudi.com/#org-moved"}', 1) if b else s

    def dangling(s):
        return s.replace('"@id": "https://prayertimessaudi.com/#org"',
                         '"@id": "https://prayertimessaudi.com/#missing"', 1)

    def broken(s):
        for pat in ('"@type":"FAQPage"', '"@type": "FAQPage"'):
            if pat in s:
                return s.replace(pat, pat.replace('FAQPage', 'FAQ"Page'), 1)
        return s

    def invisible_question(s):
        b, o = faq_block(s)
        q = o['mainEntity'][0]['name']
        return s.replace(b, b.replace(q, q + ' زيادة', 1), 1) if b else s

    def no_answer(s):
        b, o = faq_block(s)
        o['mainEntity'][0].pop('acceptedAnswer', None)
        return s.replace(b, json.dumps(o, ensure_ascii=False), 1) if b else s

    def nested_dangling(s):
        b, o = article_block(s)
        o['about'] = {'@type': 'Thing', 'isPartOf': {'@id': 'https://prayertimessaudi.com/#nowhere'}}
        return s.replace(b, json.dumps(o, ensure_ascii=False), 1) if b else s

    def nested_org_no_logo(s):
        b, o = article_block(s)
        o['author'] = {'@type': 'Organization', 'name': 'X', 'url': 'https://prayertimessaudi.com/'}
        return s.replace(b, json.dumps(o, ensure_ascii=False), 1) if b else s

    case('clean page passes', lambda s: s, expect_fail=False)
    case('Organization #org node removed', drop_org)
    case('publisher points at a missing @id', dangling)
    case('JSON-LD block does not parse', broken)
    case('FAQPage question not visible on the page', invisible_question)
    case('FAQPage question without acceptedAnswer', no_answer)
    case('reference nested one level down is dangling', nested_dangling)
    case('Organization nested in author has no logo', nested_org_no_logo)

    tmp = os.path.join(tempfile.mkdtemp(prefix='guardcases-'), 'page.html')
    bad = 0
    for name, mutate, expect_fail in cases:
        open(tmp, 'w', encoding='utf-8').write(mutate(src))
        code, out = run(tmp)
        ok = (code != 0) if expect_fail else (code == 0)
        print('%-4s %-48s exit=%d %s' % ('PASS' if ok else 'FAIL', name, code,
                                         '' if ok else out.strip().split('\n')[-1][:100]))
        if not ok:
            bad += 1
    shutil.rmtree(os.path.dirname(tmp), ignore_errors=True)
    print('%d/%d cases behaved' % (len(cases) - bad, len(cases)))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
