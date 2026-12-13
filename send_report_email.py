"""Email the current state of one report issue to the tech team.

Used as the last step of the weekly check workflows. It looks up the GitHub Issue
the check keeps (by title), and emails its text, or an "all clear" note when the
issue is closed or missing, to REPORT_TO (default techteam@sahyadrischool.org).

Needs these repository secrets (Settings -> Secrets and variables -> Actions).
They are never stored in the repository:
  SMTP_HOST      e.g. smtp.gmail.com
  SMTP_USERNAME  the mailbox that sends, e.g. an address on the school domain
  SMTP_PASSWORD  an app password for that mailbox (not the normal password)
  SMTP_PORT      optional, default 587 (STARTTLS)
If SMTP_HOST, SMTP_USERNAME or SMTP_PASSWORD is missing the script says so and
exits 0, so a missing secret never fails a check. The GitHub Issue is still the
report of record. Run with --dry-run to print the email instead of sending it.

Usage: python3 send_report_email.py "<issue title>" "<check name>"
"""
import os
import smtplib
import sys
from email.message import EmailMessage

import requests

REPO = os.environ.get("GITHUB_REPOSITORY", "Sahyadri-School/sahyadri")
TO = os.environ.get("REPORT_TO", "techteam@sahyadrischool.org")
API = f"https://api.github.com/repos/{REPO}"


def find_issue(title):
    headers = {"Accept": "application/vnd.github+json"}
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    r = requests.get(f"{API}/issues", params={"state": "all", "per_page": 100},
                     headers=headers, timeout=30)
    r.raise_for_status()
    for issue in r.json():
        if "pull_request" not in issue and issue["title"] == title:
            return issue
    return None


def main():
    dry_run = "--dry-run" in sys.argv
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 2:
        sys.exit(__doc__)
    title, check = args

    issue = find_issue(title)
    run_url = "{}/{}/actions/runs/{}".format(
        os.environ.get("GITHUB_SERVER_URL", "https://github.com"), REPO,
        os.environ.get("GITHUB_RUN_ID", ""))
    if issue and issue["state"] == "open":
        subject = f"[Sahyadri Connect] {check}: needs attention"
        body = f"{issue['body'] or ''}\n\nIssue: {issue['html_url']}\nThis run: {run_url}\n"
    else:
        subject = f"[Sahyadri Connect] {check}: all clear"
        body = f"The weekly {check.lower()} found nothing to fix.\nThis run: {run_url}\n"

    if dry_run:
        print(f"To: {TO}\nSubject: {subject}\n\n{body}")
        return

    host = os.environ.get("SMTP_HOST", "")
    user = os.environ.get("SMTP_USERNAME", "")
    password = os.environ.get("SMTP_PASSWORD", "")
    if not (host and user and password):
        print("SMTP secrets are not set, so no email was sent. "
              "The GitHub Issue is still up to date.")
        return

    msg = EmailMessage()
    msg["From"], msg["To"], msg["Subject"] = user, TO, subject
    msg.set_content(body)
    port = int(os.environ.get("SMTP_PORT") or 587)
    try:
        with smtplib.SMTP(host, port, timeout=30) as s:
            s.starttls()
            s.login(user, password)
            s.send_message(msg)
    except (smtplib.SMTPException, OSError) as e:
        # Never fail the check because mail failed; say what happened.
        print(f"::warning::Could not send the report email: {type(e).__name__}")
        return
    print(f"Emailed {check} report to {TO}")


if __name__ == "__main__":
    main()
