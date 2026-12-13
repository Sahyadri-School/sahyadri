#!/usr/bin/env python3
"""
open_yearly_checklist.py -- helper for the yearly reminder workflow
(.github/workflows/yearly-checklist.yml).

Once a year (1 June, 08:00 IST) it opens one GitHub Issue, "New school year
checklist 2027-28" (the year is worked out from the date), listing the tasks in
section 6 of HANDOVER.md ("Each school year"). The tasks are read from that
file when the script runs, so HANDOVER.md stays the single source of truth:
edit the checklist there, not here. Ends with a mention of the tech team
account so GitHub emails it.

If an issue with the same title already exists (open or closed) nothing is
created, so running it twice is harmless. Run it with --dry-run to print the
issue instead of creating it; set CHECKLIST_YEAR=2027 to pretend it is that
year's June (the school year that STARTS in that year).
"""
import datetime
import os
import re
import sys

NOTIFY = "\n\ncc @sahyadri-techteam"  # the tech team account; GitHub emails it on a mention
HANDOVER = "HANDOVER.md"
SECTION = re.compile(r"^## 6\. Each school year", re.M)


def school_year(today):
    """The school year starting this June (or the one now under way)."""
    override = os.environ.get("CHECKLIST_YEAR")
    start = int(override) if override else (today.year if today.month >= 6 else today.year - 1)
    return f"{start}–{(start + 1) % 100:02d}"


def checklist_items():
    """The '- [ ]' lines of HANDOVER.md section 6, exactly as written."""
    with open(HANDOVER, encoding="utf-8") as f:
        text = f.read()
    m = SECTION.search(text)
    if not m:
        raise SystemExit("Could not find section 6 ('Each school year') in HANDOVER.md.")
    rest = text[m.end():]
    end = re.search(r"^## ", rest, re.M)
    block = rest[:end.start()] if end else rest
    items = [l.rstrip() for l in block.splitlines() if l.startswith("- [ ]")]
    if not items:
        raise SystemExit("Section 6 of HANDOVER.md has no '- [ ]' tasks.")
    return items


def build(year_label):
    # In HANDOVER.md "this file" and "this guide" mean HANDOVER.md; say so by name here.
    items = "\n".join(checklist_items()).replace("this file", "`HANDOVER.md`").replace("this guide", "`HANDOVER.md`")
    return (
        f"A new school year ({year_label}) is starting. These are the yearly tasks from "
        f"section 6 of `HANDOVER.md`. Tick each one as it is done, then close this issue.\n\n"
        f"{items}\n\n"
        "Also worth a look at the same time: the **Stale Content** and **Broken Images** "
        "issues (if open), and that the Google Drive folders are still shared the way "
        "`HANDOVER.md` describes.\n"
    )


def main():
    dry_run = "--dry-run" in sys.argv
    title = f"New school year checklist {school_year(datetime.date.today())}"
    body = build(title.rsplit(" ", 1)[1]) + NOTIFY
    if dry_run:
        print(title + "\n\n" + body)
        return

    import requests
    repo = os.environ["GITHUB_REPOSITORY"]
    headers = {"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}",
               "Accept": "application/vnd.github+json"}
    api = f"https://api.github.com/repos/{repo}"
    resp = requests.get(f"{api}/issues", headers=headers, params={"state": "all", "per_page": 100}, timeout=30)
    resp.raise_for_status()
    if any(i["title"] == title and "pull_request" not in i for i in resp.json()):
        print(f"'{title}' already exists; nothing to do.")
        return
    created = requests.post(f"{api}/issues", headers=headers, json={"title": title, "body": body}, timeout=30)
    created.raise_for_status()
    print(f"Created issue #{created.json()['number']}: {title}")


if __name__ == "__main__":
    main()
