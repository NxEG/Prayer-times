#!/usr/bin/env python3
"""A green seal for a tree, so a push cannot ride on guards that never finished.

The guard chain takes minutes. On 28 Dec 2026 it overran the caller's timeout and the push
went out anyway: the guards had not failed, they had not run. "Timed out" and "passed" looked
the same to whoever pushed.

So the guards write a seal when they all pass:

    python3 scripts/pray_seal.py --write     # after a full green run
    python3 scripts/pray_seal.py --verify    # before a push

The seal names the tree (`git rev-parse HEAD^{tree}`), the time, and one line per guard. A
push is allowed only when the seal is for the same tree, is younger than 30 minutes, and every
guard in it is true. Anything else refuses, with the reason printed.

    tools/pray_check.sh                      # run the guards, write the seal, do not push
"""
import argparse
import json
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEAL = os.environ.get("PRAY_SEAL", "/tmp/pray-green.json")
MAX_AGE = 30 * 60

# the guards pray_push.sh runs, in order. Kept here so the seal names each one.
GUARDS = [
    "articles_xml_append_only", "sitemap_untouched", "image_check", "count_check",
    "sync_blog_sitemap", "sync_imsakiya_sitemap", "build_cities_sitemap", "check_sitemaps",
    "check_structured_data", "check_inlinks", "check_specs", "check_pdf_dates",
    "check_pdf_text", "check_build_reproduces_changed",
    "check_city_duplication",
    "check_published_urls",
]


def tree():
    r = subprocess.run(["git", "-C", ROOT, "rev-parse", "HEAD^{tree}"],
                       capture_output=True, text=True)
    return r.stdout.strip()


def write(results=None):
    data = {"tree": tree(), "ts": int(time.time()),
            "commit": subprocess.run(["git", "-C", ROOT, "rev-parse", "--short", "HEAD"],
                                     capture_output=True, text=True).stdout.strip(),
            "guards": results or {g: True for g in GUARDS}}
    with open(SEAL, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    print("seal written: tree %s, %d guard(s)" % (data["tree"][:12], len(data["guards"])))
    return 0


def verify(quiet=False):
    def say(msg):
        if not quiet:
            print(msg)
    if not os.path.exists(SEAL):
        say("no seal: run tools/pray_check.sh and let the guards finish")
        return 1
    try:
        data = json.load(open(SEAL, encoding="utf-8"))
    except ValueError:
        say("seal is unreadable: run tools/pray_check.sh again")
        return 1
    now_tree = tree()
    if data.get("tree") != now_tree:
        say("seal is for tree %s, this is %s: the tree changed since the guards ran"
            % (str(data.get("tree"))[:12], now_tree[:12]))
        return 1
    age = int(time.time()) - int(data.get("ts", 0))
    if age > MAX_AGE:
        say("seal is %d minutes old (max %d): run tools/pray_check.sh again"
            % (age // 60, MAX_AGE // 60))
        return 1
    red = [g for g, ok in data.get("guards", {}).items() if not ok]
    if red:
        say("seal has failed guard(s): %s" % ", ".join(red))
        return 1
    say("seal ok: tree %s, %d minutes old, %d guards green"
        % (now_tree[:12], age // 60, len(data.get("guards", {}))))
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--verify", action="store_true")
    a = ap.parse_args()
    if a.write:
        return write()
    return verify()


if __name__ == "__main__":
    sys.exit(main())
