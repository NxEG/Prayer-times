#!/usr/bin/env python3
"""Dispatch the daily refresh when the published times are not today's.

The cron is not a source of trust: on 1 Jan 2027 the 17:00Z job started at 22:32Z, and
over the previous fortnight its median start was 8.7 hours late. So the guard asks the
output, not the schedule: does the page on disk carry today's date in Riyadh?

    python3 scripts/stale_guard.py --selftest    # offline, no network, no token
    python3 scripts/stale_guard.py --check
    python3 scripts/stale_guard.py --dispatch    # needs GITHUB_TOKEN
"""
from __future__ import annotations

import datetime
import json
import os
import re
import sys
import urllib.request
from zoneinfo import ZoneInfo

REPO = os.environ.get("GITHUB_REPOSITORY", "NxEG/Prayer-times")
API = os.environ.get("GUARD_API_BASE", "https://api.github.com")
WORKFLOW = "update-times.yml"
REF = os.environ.get("GITHUB_REF_NAME", "main")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = os.path.join(ROOT, "prayer-times-riyadh.html")
BUSY = {"queued", "in_progress", "waiting", "requested", "pending"}
DATE = re.compile(r'"dateModified"\s*:\s*"(\d{4}-\d{2}-\d{2})"')


def today_riyadh() -> str:
    return datetime.datetime.now(ZoneInfo("Asia/Riyadh")).strftime("%Y-%m-%d")


def page_date(path: str = PAGE) -> str | None:
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            m = DATE.search(fh.read())
        return m.group(1) if m else None
    except OSError:
        return None


def decide(stamp: str | None, today: str, runs: list[dict]) -> tuple[str, str]:
    if any(r.get("status") in BUSY for r in runs):
        return "skip", "a refresh is already queued or running"
    if stamp is None:
        return "dispatch", "the page carries no date at all"
    if stamp != today:
        return "dispatch", "the page is dated %s, today in Riyadh is %s" % (stamp, today)
    return "skip", "the page is dated today (%s)" % today


def http_json(url: str, token: str, method: str = "GET", body: dict | None = None):
    req = urllib.request.Request(url, method=method)
    req.add_header("Authorization", "Bearer " + token)
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("X-GitHub-Api-Version", "2022-11-28")
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req, data=data, timeout=30) as r:
        raw = r.read()
        return json.loads(raw) if raw.strip() else {}


def recent_runs(token: str) -> list[dict]:
    url = f"{API}/repos/{REPO}/actions/workflows/{WORKFLOW}/runs?per_page=5"
    return http_json(url, token).get("workflow_runs", [])


def dispatch(token: str) -> None:
    http_json(f"{API}/repos/{REPO}/actions/workflows/{WORKFLOW}/dispatches", token,
              method="POST", body={"ref": REF})


def selftest() -> int:
    cases = [
        ("today", "2027-01-01", "2027-01-01", [], "skip"),
        ("yesterday", "2026-12-31", "2027-01-01", [], "dispatch"),
        ("two days old", "2026-12-30", "2027-01-01", [], "dispatch"),
        ("no date", None, "2027-01-01", [], "dispatch"),
        ("today but a run is in progress", "2027-01-01", "2027-01-01", [{"status": "in_progress"}], "skip"),
        ("stale but a run is queued", "2026-12-31", "2027-01-01", [{"status": "queued"}], "skip"),
        ("stale and the last run finished", "2026-12-31", "2027-01-01", [{"status": "completed"}], "dispatch"),
    ]
    bad = 0
    for name, stamp, today, runs, want in cases:
        got, why = decide(stamp, today, runs)
        ok = got == want
        bad += 0 if ok else 1
        print(("ok   " if ok else "FAIL ") + f"{name}: {got} ({why})")
    print(f"{len(cases) - bad}/{len(cases)} cases pass")
    return 1 if bad else 0


def main() -> int:
    mode = sys.argv[1] if len(sys.argv) > 1 else "--check"
    if mode == "--selftest":
        return selftest()
    today, stamp = today_riyadh(), page_date()
    if mode == "--check":
        action, why = decide(stamp, today, [])
        print(f"page date {stamp or 'none'}, today {today} -> {action} ({why})")
        return 0
    if mode != "--dispatch":
        print("usage: --selftest | --check | --dispatch")
        return 2
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        print("GITHUB_TOKEN is not set")
        return 2
    action, why = decide(stamp, today, recent_runs(token))
    print(f"page date {stamp or 'none'}, today {today} -> {action} ({why})")
    if action == "dispatch":
        dispatch(token)
        print(f"dispatched {WORKFLOW} on {REF}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
