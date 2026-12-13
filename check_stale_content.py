#!/usr/bin/env python3
"""
check_stale_content.py -- helper for the weekly stale-content workflow
(.github/workflows/stale-content.yml).

Finds the newest entry date in each content section and compares it with that
section's limit (SECTIONS below). Keeps one GitHub Issue titled ISSUE_TITLE:
  - some section is overdue: creates the issue (or reopens it) and posts a
    comment when the list of overdue sections changes; otherwise it only
    refreshes the issue text, so nobody is pinged every week.
  - nothing is overdue: closes an open issue with an "all clear" comment, and
    stays silent if there is no open issue.

Entries dated in the future are ignored (Jekyll does not publish them yet).
Run it with --dry-run to print the report without touching GitHub.
"""
import datetime
import glob
import os
import re
import sys

NOTIFY = "\n\ncc @sahyadri-techteam"  # the tech team account; GitHub emails it on a mention

ISSUE_TITLE = "Stale Content"
MARKER = "<!-- stale-sections:"

# folder, label, days without a new entry before it is flagged. The limits are
# generous on purpose: school holidays (June, December) leave real gaps.
SECTIONS = [
    ("_posts", "Newsletter", 75),
    ("_activities", "Activities", 120),
    ("_photos", "Photos", 90),
    ("_videos", "Videos", 90),
    ("_kfi", "Krishnamurti", 120),
]


def entry_date(path):
    text = open(path, encoding="utf-8").read()
    front = re.match(r"---\n(.*?)\n---", text, re.S)
    found = re.search(r"^date:\s*[\"']?(\d{4}-\d{2}-\d{2})", front.group(1), re.M) if front else None
    found = found or re.search(r"(\d{4}-\d{2}-\d{2})", os.path.basename(path))
    return datetime.date.fromisoformat(found.group(1)) if found else None


def newest_per_section(today):
    rows = []
    for folder, label, limit in SECTIONS:
        dates = [d for d in map(entry_date, glob.glob(folder + "/*.md")) if d and d <= today]
        newest = max(dates) if dates else None
        age = (today - newest).days if newest else None
        rows.append((label, newest, age, limit, age is None or age > limit))
    return rows


def build_body(rows):
    stale = [r for r in rows if r[4]]
    lines = [
        "These sections of the site have had no new entry for longer than expected.",
        "This is a reminder for whoever adds content in the CMS; it does not affect the live site.",
        "",
        "| Section | Newest entry | Days ago | Flagged after |",
        "|---|---|---|---|",
    ]
    for label, newest, age, limit, is_stale in rows:
        flag = "**overdue**" if is_stale else "ok"
        lines.append(f"| {label} | {newest or 'none'} | {age if age is not None else '-'} ({flag}) | {limit} days |")
    lines += [
        "",
        "Holidays cause real gaps; if a gap is expected, close this issue. It reopens only when "
        "the list of overdue sections changes.",
        "",
        MARKER + ",".join(sorted(r[0] for r in stale)) + " -->",
    ]
    return "\n".join(lines)


def main():
    dry_run = "--dry-run" in sys.argv
    rows = newest_per_section(datetime.date.today())
    stale_now = sorted(r[0] for r in rows if r[4])
    body = build_body(rows)

    if dry_run:
        print(body)
        print("\nOverdue:", ", ".join(stale_now) or "none")
        return

    import requests

    repo = os.environ["GITHUB_REPOSITORY"]
    api = f"https://api.github.com/repos/{repo}"
    headers = {"Authorization": f"token {os.environ['GITHUB_TOKEN']}", "Accept": "application/vnd.github+json"}

    resp = requests.get(f"{api}/issues", headers=headers, params={"state": "all", "per_page": 100})
    resp.raise_for_status()
    existing = next((i for i in resp.json() if i["title"] == ISSUE_TITLE and "pull_request" not in i), None)

    if not stale_now:
        print("Nothing overdue.")
        if existing and existing["state"] == "open":
            requests.post(f"{api}/issues/{existing['number']}/comments", headers=headers,
                          json={"body": "Every section has a recent entry now, closing." + NOTIFY}).raise_for_status()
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
    changed = previous_set != stale_now
    if existing["state"] == "closed" and not changed:
        print(f"Issue #{existing['number']} was closed and the overdue sections are the same; leaving it.")
        return
    requests.patch(f"{api}/issues/{existing['number']}", headers=headers,
                   json={"body": body + NOTIFY, "state": "open"}).raise_for_status()
    if changed:
        requests.post(f"{api}/issues/{existing['number']}/comments", headers=headers,
                      json={"body": "Overdue sections now: " + ", ".join(stale_now) + "." + NOTIFY}).raise_for_status()
        print(f"Updated and commented on issue #{existing['number']}")
    else:
        print(f"Refreshed issue #{existing['number']} (no change in overdue sections)")

if __name__ == "__main__":
    main()
