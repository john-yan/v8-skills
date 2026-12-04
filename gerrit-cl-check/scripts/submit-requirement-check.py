#!/usr/bin/env python3
"""Check Gerrit submit requirements for a CL.

Usage: submit-requirement-check.py [--issue=ISSUE_NUMBER]
  --issue=N   Check CL with this issue number
  (no args)   Use the current branch's issue from `git cl issue`

Prints: READY, NOT_READY, MERGE_CONFLICT, or ERROR
"""

import argparse
import json
import subprocess
import sys
import urllib.request


def get_issue_number():
    result = subprocess.run(
        ["git", "cl", "issue"], capture_output=True, text=True
    )
    for line in result.stdout.splitlines():
        if "Issue number:" in line:
            parts = line.split("Issue number:")
            if len(parts) > 1:
                num = parts[1].strip().split()[0]
                if num.isdigit():
                    return num
    return None


def gerrit_get(path):
    url = f"https://chromium-review.googlesource.com{path}"
    with urllib.request.urlopen(url) as resp:
        body = resp.read().decode()
        body = body.split("\n", 1)[-1]
        return json.loads(body)


def fetch_cl_detail(issue):
    return gerrit_get(f"/changes/{issue}/detail?o=SUBMIT_REQUIREMENTS")


def fetch_mergeable(issue):
    return gerrit_get(f"/changes/{issue}/revisions/current/mergeable")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--issue", help="Gerrit issue number")
    args = parser.parse_args()

    issue = args.issue or get_issue_number()
    if not issue:
        print("Result: ERROR")
        print("No issue number found for current branch.")
        return

    print(f"CL: https://chromium-review.googlesource.com/c/v8/v8/+/{issue}")
    print()

    detail = fetch_cl_detail(issue)
    merge_info = fetch_mergeable(issue)

    if not merge_info.get("mergeable", True):
        print("  !! MERGE CONFLICT — needs rebase")
        print()
        print("Result: MERGE_CONFLICT")
        return

    reqs = [
        r
        for r in detail.get("submit_requirements", [])
        if r["status"] != "NOT_APPLICABLE"
    ]

    all_satisfied = True
    for r in reqs:
        status = r["status"]
        mark = "✓" if status == "SATISFIED" else "✗"
        print(f"  {mark} {r['name']}: {status}")
        if status != "SATISFIED":
            all_satisfied = False

    print()
    if all_satisfied and reqs:
        print("Result: READY")
    else:
        print("Result: NOT_READY")


if __name__ == "__main__":
    main()
