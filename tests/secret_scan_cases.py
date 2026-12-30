#!/usr/bin/env python3
"""Prove tools/secret_scan.sh still catches a credential and still lets a template through.

Each case is a throwaway git repo with one tracked file, and the scanner must return
the exit code the case demands. Two directions matter equally: a scanner that never
fails is decoration, and a scanner that fails on a format string blocks every push
until someone decides to ignore it - which is how a real credential gets waved through.

30 Dec 2026: the scanner refused a push because scripts/alarm_check.py:44 holds
    url = "https://x-access-token:%s@github.com/%s.git" % (token, full)
The userinfo pattern began matching after the %s and read "s" as the password. The
template is now reported and not counted; the cases below hold that line and the real
shapes beside it.

Run: python3 tests/secret_scan_cases.py
"""
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SCAN = os.path.join(os.path.dirname(HERE), 'tools', 'secret_scan.sh')

# The credential fixtures are assembled at runtime: a literal URL with a password in this
# file would itself be a hit, and a scanner that flags its own test is a scanner nobody runs.
URL_SCHEME = 'https://'
REAL_PW = 'real' + 'token' + '123456'

CASES = [
    # (name, file body, expected exit code)
    ('template %s passes',
     'url = "https://x-access-token:%s@github.com/%s.git" % (token, full)\n', 0),
    ('template %d passes',
     'url = "https://user:%d@example.test/x" % n\n', 0),
    ('template braces pass',
     'url = "https://user:{token}@github.com/x.git".format(token=t)\n', 0),
    ('clean file passes',
     'print("nothing to see")\n', 0),
    ('github token fails',
     'TOKEN = "ghp_%s"\n' % ('a' * 36), 1),
    ('url with a real password fails',
     'url = "' + URL_SCHEME + 'user:' + REAL_PW + '@github.com/x.git"\n', 1),
]


# The value pass reads the token out of the remote URL, so it needs a remote. The remote is
# written into .git/config directly: `git remote add` is refused by some sandboxes, and the
# shape under test is the config line, not the command that writes it.
TOKEN_VALUE = 'real' + 'token' + '987654'
REMOTE_CASES = [
    # (name, remote url, file body, expected exit code)
    ('remote user:token finds it',
     'https://x-access-token:' + TOKEN_VALUE + '@github.com/NxEG/seocraft.git',
     'x = "' + TOKEN_VALUE + '"\n', 1),
    ('bare username is not a token',
     'https://NxEG@github.com/NxEG/seocraft.git',
     'print("nothing to see")\n', 0),
    ('token-shaped url, clean tree',
     'https://x-access-token:' + 'a' * 40 + '@github.com/NxEG/seocraft.git',
     'print("nothing to see")\n', 0),
]


def run_remote_case(name, url, body, want):
    d = tempfile.mkdtemp(prefix='scan-remote-')
    try:
        subprocess.run(['git', 'init', '-q', d], check=True)
        subprocess.run(['git', '-C', d, 'config', 'user.email', 't@example.test'], check=True)
        subprocess.run(['git', '-C', d, 'config', 'user.name', 'test'], check=True)
        with open(os.path.join(d, '.git', 'config'), 'a', encoding='utf-8') as fh:
            fh.write('\n[remote "origin"]\n\turl = %s\n' % url)
        with open(os.path.join(d, 'sample.py'), 'w', encoding='utf-8') as fh:
            fh.write(body)
        subprocess.run(['git', '-C', d, 'add', '-A'], check=True)
        subprocess.run(['git', '-C', d, 'commit', '-qm', 'case'], check=True)
        r = subprocess.run(['bash', SCAN, d], capture_output=True, text=True)
        ok = r.returncode == want
        print(('PASS  ' if ok else 'FAIL  ') + '%-28s exit %d (want %d)' % (name, r.returncode, want))
        if not ok:
            print('      ' + (r.stdout or r.stderr).strip().replace('\n', '\n      ')[:600])
        return ok
    finally:
        shutil.rmtree(d, ignore_errors=True)


def run_case(name, body, want):
    d = tempfile.mkdtemp(prefix='scan-case-')
    try:
        subprocess.run(['git', 'init', '-q', d], check=True)
        subprocess.run(['git', '-C', d, 'config', 'user.email', 't@example.test'], check=True)
        subprocess.run(['git', '-C', d, 'config', 'user.name', 'test'], check=True)
        path = os.path.join(d, 'sample.py')
        with open(path, 'w', encoding='utf-8') as fh:
            fh.write(body)
        subprocess.run(['git', '-C', d, 'add', '-A'], check=True)
        subprocess.run(['git', '-C', d, 'commit', '-qm', 'case'], check=True)
        r = subprocess.run(['bash', SCAN, d], capture_output=True, text=True)
        ok = r.returncode == want
        print(('PASS  ' if ok else 'FAIL  ') + '%-28s exit %d (want %d)' % (name, r.returncode, want))
        if not ok:
            print('      ' + (r.stdout or r.stderr).strip().replace('\n', '\n      ')[:600])
        return ok
    finally:
        shutil.rmtree(d, ignore_errors=True)


def main():
    ok = sum(1 for name, body, want in CASES if run_case(name, body, want))
    ok += sum(1 for name, url, body, want in REMOTE_CASES if run_remote_case(name, url, body, want))
    total = len(CASES) + len(REMOTE_CASES)
    print('%d/%d cases behaved' % (ok, total))
    return 0 if ok == total else 1


if __name__ == '__main__':
    sys.exit(main())
