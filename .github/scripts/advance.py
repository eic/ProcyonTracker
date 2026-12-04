#!/usr/bin/env python3
"""Advance tracker issues by what has been merged and pinned elsewhere.

A pull request in one of the Procyon repositories that makes the fix of a tracker issue carries,
on a line of its own in its description,

    <!--procyon-fixes:v1 {"issue":"eic/ProcyonTracker#<n>"}-->

For every open issue of the tracker this script reads the pull requests that refer to it (GitHub
records the cross-reference on the issue's timeline), keeps those of the trusted repositories that
carry the marker for this issue, and records two observable stages with a label and one comment:

  fix-merged  such a pull request is merged;
  rolled-out  for an issue of class `plan`: the pin of the plans repository in the code
              repository (`plans.lock`) contains the merge commit of the amendment.

It decides nothing: `accepted`, `declined` and closing stay with a human, and a human can remove a
label it applied. It reads public repositories and writes only to the tracker's own issues, so it
needs no credential beyond the workflow's token.

    advance.py [--dry-run]

Environment: GITHUB_TOKEN, TRACKER (default eic/ProcyonTracker).
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import re
import sys
import urllib.error
import urllib.request

TRACKER = "eic/ProcyonTracker"
CODE = "eic/Procyon"
PLANS = "eic/ProcyonAnalyses"
# Only a pull request merged in one of these counts: merging there is a human's act.
TRUSTED = (CODE, PLANS, "eic/ProcyonReview", "eic/ProcyonWorker")
FIXES = re.compile(r"<!--procyon-fixes:v1 (\{[^}]*\})-->")
TRACKED = re.compile(r"<!--procyon-tracker:v1 (\{[^}]*\})-->")
PIN = re.compile(r'^commit\s*=\s*"([0-9a-f]{40})"', re.MULTILINE)
FIX_MERGED, ROLLED_OUT = "fix-merged", "rolled-out"
SIGNATURE = "Recorded by the tracker's `advance` workflow from the linked pull requests; a human can undo it."


def api(path: str, method: str = "GET", data: object = None) -> object:
    """One call of the GitHub REST API; None for a 404."""
    request = urllib.request.Request(f"https://api.github.com/{path}", method=method)
    request.add_header("Accept", "application/vnd.github+json")
    if os.environ.get("GITHUB_TOKEN"):
        request.add_header("Authorization", f"Bearer {os.environ['GITHUB_TOKEN']}")
    body = json.dumps(data).encode() if data is not None else None
    try:
        with urllib.request.urlopen(request, body, timeout=60) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        if error.code == 404:
            return None
        raise


def pages(path: str, get=api) -> list:
    """Every item of a paginated listing."""
    items, page = [], 1
    while True:
        batch = get(f"{path}{'&' if '?' in path else '?'}per_page=100&page={page}") or []
        items += batch
        if len(batch) < 100:
            return items
        page += 1


def fixes(body: object, tracker: str) -> set[int]:
    """The numbers of the tracker issues a pull-request description says it fixes."""
    numbers = set()
    for found in FIXES.findall(body if isinstance(body, str) else ""):
        try:
            issue = json.loads(found).get("issue")
        except (json.JSONDecodeError, AttributeError):
            continue
        match = re.fullmatch(r"([\w.-]+/[\w.-]+)#([1-9][0-9]*)", issue) if isinstance(issue, str) else None
        if match and match.group(1).lower() == tracker.lower():
            numbers.add(int(match.group(2)))
    return numbers


def issue_class(issue: dict) -> str | None:
    """The class of an issue: from its `class: <x>` label, else from its marker."""
    for label in issue.get("labels") or []:
        if label.get("name", "").startswith("class: "):
            return label["name"][len("class: ") :]
    found = TRACKED.findall(issue.get("body") or "")
    try:
        return json.loads(found[0]).get("class") if len(found) == 1 else None
    except (json.JSONDecodeError, AttributeError):
        return None


def fixing_pulls(number: int, tracker: str, get=api) -> list[dict]:
    """The merged pull requests of the trusted repositories that carry the marker for this issue."""
    merged = []
    for event in pages(f"repos/{tracker}/issues/{number}/timeline", get):
        source = (event.get("source") or {}).get("issue") or {} if event.get("event") == "cross-referenced" else {}
        repo = (source.get("repository") or {}).get("full_name", "")
        if "pull_request" not in source or repo.lower() not in (name.lower() for name in TRUSTED):
            continue
        # The timeline's copy can be stale: read the pull request itself.
        pull = get(f"repos/{repo}/pulls/{source['number']}") or {}
        if pull.get("merged") and number in fixes(pull.get("body"), tracker):
            merged.append({"repo": repo, "number": pull["number"], "sha": pull["merge_commit_sha"], "url": pull["html_url"]})
    return sorted(merged, key=lambda pull: (pull["repo"], pull["number"]))


def plans_pin(get=api) -> str | None:
    """The commit of the plans repository the code repository pins on its default branch."""
    lock = get(f"repos/{CODE}/contents/plans.lock") or {}
    found = PIN.search(base64.b64decode(lock.get("content", "")).decode("utf-8", "replace"))
    return found.group(1) if found else None


def pinned(sha: str, pin: str | None, get=api) -> bool:
    """Whether the pin contains the commit `sha` of the plans repository."""
    if not pin:
        return False
    comparison = get(f"repos/{PLANS}/compare/{sha}...{pin}") or {}
    return comparison.get("status") in ("ahead", "identical")


def decide(issue: dict, tracker: str, get=api) -> list[tuple[str, str]]:
    """The (label, comment) pairs this issue has earned and does not carry yet."""
    labels = {label.get("name") for label in issue.get("labels") or []}
    if "declined" in labels:
        return []
    pulls = fixing_pulls(issue["number"], tracker, get)
    if not pulls:
        return []
    steps = []
    listed = "\n".join(f"- {pull['url']} merged as `{pull['sha']}`" for pull in pulls)
    if FIX_MERGED not in labels:
        steps.append((FIX_MERGED, f"**fix-merged.** The fix is merged where it belongs:\n\n{listed}\n\n{SIGNATURE}"))
    if ROLLED_OUT not in labels and issue_class(issue) == "plan":
        amendments = [pull for pull in pulls if pull["repo"].lower() == PLANS.lower()]
        pin = plans_pin(get) if amendments else None
        if amendments and all(pinned(pull["sha"], pin, get) for pull in amendments):
            steps.append(
                (
                    ROLLED_OUT,
                    f"**rolled-out.** `plans.lock` of {CODE} pins `{pin}`, which contains the amendment. The issue "
                    f"closes when the analysis that met it is in line with the amended plan.\n\n{SIGNATURE}",
                )
            )
    return steps


def main(argv: list[str] | None = None, get=api, send=api) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dry-run", action="store_true", help="say what would be recorded, and record nothing")
    arguments = parser.parse_args(argv)
    tracker = os.environ.get("TRACKER", "").strip() or TRACKER
    for issue in pages(f"repos/{tracker}/issues?state=open", get):
        if "pull_request" in issue:
            continue
        for label, comment in decide(issue, tracker, get):
            print(f"#{issue['number']}: {label}")
            if not arguments.dry_run:
                send(f"repos/{tracker}/issues/{issue['number']}/labels", "POST", {"labels": [label]})
                send(f"repos/{tracker}/issues/{issue['number']}/comments", "POST", {"body": comment})
    return 0


if __name__ == "__main__":
    sys.exit(main())
