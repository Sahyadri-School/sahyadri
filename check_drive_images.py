#!/usr/bin/env python3
"""
check_drive_images.py -- helper for the weekly broken-images workflow
(.github/workflows/broken-images.yml).

Finds every Google Drive image ID used in the content collections and checks
that Google actually serves it as a picture to a visitor who is not signed in.
The usual failure is a Drive file that is not shared "Anyone with the link can
view": the page builds fine, but the picture is an empty box.

Keeps one GitHub Issue titled ISSUE_TITLE:
  - problems found: creates (or reopens) the issue and comments when the set of
    broken images changes; otherwise it only refreshes the issue text.
  - a person closed the issue and nothing changed: leaves it closed.
  - nothing broken: closes an open issue with an "all clear" comment.
Network trouble (timeouts, 429, 5xx) is never reported as a broken image. If
too many checks cannot be completed, the run changes nothing.

Run with --dry-run to print the report without touching GitHub.
"""
import concurrent.futures
import glob
import os
import re
import sys
import time

import requests

NOTIFY = "\n\ncc @sahyadri-techteam"  # the tech team account; GitHub emails it on a mention

ISSUE_TITLE = "Broken Images"
MARKER = "<!-- broken-images:"
FOLDERS = ["_posts", "_activities", "_profiles", "_photos", "_videos", "_kfi"]
ID_FIELDS = ["image", "image_id", "image2", "image3", "image4", "image5",
             "drive_id", "profile-image", "profile_image", "thumbnail"]
ID_PATTERN = re.compile(r"[A-Za-z0-9_-]{20,}")
MAX_UNCHECKED_SHARE = 0.25


def collect_ids():
    found = {}
    for folder in FOLDERS:
        for path in sorted(glob.glob(folder + "/*.md")):
            text = open(path, encoding="utf-8").read()
            front = re.match(r"---\n(.*?)\n---", text, re.S)
            if not front:
                continue
            for field, value in re.findall(r"^([A-Za-z0-9_-]+):\s*(.*?)\s*$", front.group(1), re.M):
                value = value.strip("\"'")
                if field in ID_FIELDS and ID_PATTERN.fullmatch(value):
                    found.setdefault(value, []).append((path, field))
    return found


def classify(file_id):
    """Return (status, reason): status is 'ok', 'broken' or 'unchecked'."""
    url = f"https://lh3.googleusercontent.com/d/{file_id}=w64"
    for attempt in range(2):
        try:
            resp = requests.get(url, timeout=30, allow_redirects=True)
        except requests.RequestException:
            if attempt == 0:
                time.sleep(5)
                continue
            return "unchecked", "no answer from Google"
        host = requests.utils.urlparse(resp.url).netloc
        if host.startswith("accounts.google."):
            return "broken", "not shared publicly (Google asks visitors to sign in)"
        if resp.status_code == 404:
            return "broken", "file not found (deleted, or the ID is wrong)"
        if resp.status_code == 403:
            return "broken", "Google refused access (usually: not shared publicly)"
        if resp.status_code == 429 or resp.status_code >= 500:
            if attempt == 0:
                time.sleep(5)
                continue
            return "unchecked", f"Google answered {resp.status_code}"
        if resp.status_code == 200 and resp.headers.get("content-type", "").startswith("image/"):
            return "ok", ""
        return "broken", f"Google did not return a picture (status {resp.status_code})"
    return "unchecked", "no answer from Google"


def build_body(problems, checked, unchecked):
    lines = [
        "These images are used on the site, but Google does not serve them to an ordinary visitor, "
        "so the page shows an empty box. The site itself builds fine; the fix is in Google Drive.",
        "",
        "**How to fix:** open the file in Google Drive, choose Share, and set General access to "
        "\"Anyone with the link\" (Viewer). Or, if the file was deleted or replaced, put the new file's "
        "ID in the entry in the CMS. Nothing needs redeploying.",
        "",
        "| Where it is used | Field | Problem |",
        "|---|---|---|",
    ]
    for file_id, reason, uses in problems:
        for path, field in uses:
            lines.append(f"| `{path}` | `{field}` | {reason} |")
    lines += [
        "",
        f"Checked {checked} images this run ({unchecked} could not be checked and are not reported). "
        "If a gap is intended, close this issue; it reopens only if the list of broken images changes.",
        "",
        MARKER + ",".join(sorted(p[0] for p in problems)) + " -->",
    ]
    return "\n".join(lines)


def main():
    dry_run = "--dry-run" in sys.argv
    ids = collect_ids()
    print(f"Checking {len(ids)} Drive image IDs...")
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        results = dict(zip(ids, pool.map(classify, ids)))
    problems = sorted(
        ((i, r[1], ids[i]) for i, r in results.items() if r[0] == "broken"),
        key=lambda p: p[2][0],
    )
    unchecked = sum(1 for r in results.values() if r[0] == "unchecked")
    checked = len(ids) - unchecked
    broken_now = sorted(p[0] for p in problems)

    if ids and unchecked / len(ids) > MAX_UNCHECKED_SHARE:
        print(f"Only {checked} of {len(ids)} images could be checked; leaving everything as it is.")
        return

    body = build_body(problems, checked, unchecked)
    if dry_run:
        print(body if problems else "No broken images.")
        print(f"\nBroken: {len(problems)}, checked: {checked}, could not check: {unchecked}")
        return

    repo = os.environ["GITHUB_REPOSITORY"]
    api = f"https://api.github.com/repos/{repo}"
    headers = {"Authorization": f"token {os.environ['GITHUB_TOKEN']}", "Accept": "application/vnd.github+json"}
    listing = requests.get(f"{api}/issues", headers=headers, params={"state": "all", "per_page": 100})
    listing.raise_for_status()
    existing = next((i for i in listing.json() if i["title"] == ISSUE_TITLE and "pull_request" not in i), None)

    if not problems:
        print("No broken images.")
        if existing and existing["state"] == "open":
            requests.post(f"{api}/issues/{existing['number']}/comments", headers=headers,
                          json={"body": "Every image loads now, closing." + NOTIFY}).raise_for_status()
            requests.patch(f"{api}/issues/{existing['number']}", headers=headers,
                           json={"state": "closed"}).raise_for_status()
            print(f"Closed issue #{existing['number']}")
        return

    if existing is None:
        created = requests.post(f"{api}/issues", headers=headers, json={"title": ISSUE_TITLE, "body": body + NOTIFY})
        created.raise_for_status()
        print(f"Created issue #{created.json()['number']}")
        return

    previous = re.search(re.escape(MARKER) + r"([^>]*?) -->", existing.get("body") or "")
    previous_set = sorted(filter(None, previous.group(1).split(","))) if previous else []
    changed = previous_set != broken_now
    if existing["state"] == "closed" and not changed:
        print(f"Issue #{existing['number']} was closed and the broken images are the same; leaving it.")
        return
    requests.patch(f"{api}/issues/{existing['number']}", headers=headers,
                   json={"body": body + NOTIFY, "state": "open"}).raise_for_status()
    if changed:
        requests.post(f"{api}/issues/{existing['number']}/comments", headers=headers,
                      json={"body": f"The list of broken images changed: {len(problems)} now." + NOTIFY}).raise_for_status()
        print(f"Updated and commented on issue #{existing['number']}")
    else:
        print(f"Refreshed issue #{existing['number']} (no change)")


if __name__ == "__main__":
    main()
