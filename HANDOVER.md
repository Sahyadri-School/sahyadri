# Handover guide for Sahyadri Connect

For the next group of students and staff who look after this site. It explains **where everything lives, what runs by itself, what to do when something breaks, and what to do each school year.** It deliberately contains no passwords or private details (this repository is public). Fill in the private checklist (who owns each account, backup owners, renewal dates) separately and keep it somewhere only the team can see, such as a school shared drive.

First written 8 October 2026; last reviewed 2 January 2027. If something here no longer matches reality, fix this file and change the date.

Related guides: [`CMS-GUIDE.md`](CMS-GUIDE.md) (adding content, step by step), [`CONTENT-GUIDE.md`](CONTENT-GUIDE.md) (what each field means), [`README.md`](README.md) (technical detail).

## 1. How the site works, in one minute

1. Editors write content in **Pages CMS** (`app.pagescms.org`, signed in with GitHub).
2. Every save is stored as a change (a "commit") in the **GitHub repository** `Sahyadri-School/sahyadri`, on the `master` branch.
3. Each change starts a **build** in GitHub Actions (about a minute). If it succeeds, the result is published by **GitHub Pages** at `connect.sahyadrischool.org`. If it fails, **the live site simply stays on the previous version.**
4. Photos, thumbnails and PDFs are not stored in the repository; they live in **Google Drive** and are shown by their file ID.
5. Reader comments are stored in **Firebase**; the moderator is emailed through **EmailJS** and approves from a link in that email.

The CMS only covers *content*. Changes to how the site looks or works (CSS, HTML, templates) are changes to files in the repository and go live the moment they reach `master`, so test them first (see section 7).

## 2. Where everything lives

| What | What it does for the site | Where it is set up | Who needs access |
|---|---|---|---|
| GitHub repository | All content, code and history; deploys from here | `github.com/Sahyadri-School/sahyadri` → Settings → Collaborators | At least two named admins |
| GitHub Pages | Hosts the site; renews the HTTPS certificate by itself | Repo → Settings → Pages; the custom domain is the `CNAME` file | Repo admins |
| Pages CMS | The editing screens | `app.pagescms.org`; its settings are in `.pages.yml`; each editor needs **write** access to the repository | Every editor, with their own GitHub account |
| Domain and DNS | Points `connect.sahyadrischool.org` at GitHub Pages | **Not in this repository.** It is a subdomain of the school's main domain, managed by whoever runs the school's DNS (the site appears to be served through Cloudflare; confirm this) | The school's domain/DNS administrator |
| Firebase project `comments-for-connect` | Stores comments; Google sign-in; the comment **security rules** | `console.firebase.google.com` | At least two people |
| EmailJS | Emails the moderator when a comment arrives | `emailjs.com`; its IDs and public key are in `_config.yml` (public by design) | Owner of the moderator mailbox |
| Moderator mailbox | Receives notifications; its Google account is the one allowed to approve comments | `comments-moderator-email` in `_config.yml` **and** typed into the Firebase security rules. If it ever changes, change both | Two or more people |
| Google Drive | Every photo thumbnail and PDF. Files must be shared "Anyone with the link can view" | The Drive folders the team uploads to | The folder owner, plus a backup owner |
| Google Analytics 4 | Visitor statistics | The measurement ID is typed into `_includes/analytics.html`. The repo does not say who owns the property: find out and record it | Whoever owns the property |
| Third-party libraries | Bootstrap, jQuery, Popper, Font Awesome and Google Fonts load from other websites; there is nothing to configure, but if one of them disappears the styling can break | `_includes/head.html`, `_includes/footer-scripts.html` | n/a |

### Who looks after each section

A section with no named owner goes stale: the weekly "Stale Content" issue only reminds, and someone has to act on it. The last column names who to contact: a shared school mailbox where one exists, a person otherwise. Update it every June (section 6). This repository is public, so avoid students' names and personal addresses here; put those in the private checklist.

| Section (CMS name) | What it is | The check flags it after | Owner |
|---|---|---|---|
| Newsletter Posts | Issues of the school newsletter (`/posts/`) | 75 days with no new entry | `techteam@sahyadrischool.org` and `archives@sahyadrischool.org` (shared mailboxes) |
| Activities | Pages about school activities and clubs | 120 days | `techteam@sahyadrischool.org` and `archives@sahyadrischool.org` (shared mailboxes) |
| Profiles | One page per student or staff member | not checked | `techteam@sahyadrischool.org` and `archives@sahyadrischool.org` (shared mailboxes) |
| Photos | Photo albums, linking to Google Photos | 90 days | `techteam@sahyadrischool.org` and `archives@sahyadrischool.org` (shared mailboxes) |
| Videos | YouTube videos | 90 days | `techteam@sahyadrischool.org` and `archives@sahyadrischool.org` (shared mailboxes) |
| Krishnamurti / Weekly Excerpts | Weekly excerpts from the Krishnamurti Foundation | 120 days | Krishnamurti page editor (a named staff member; the name is in the private checklist) |
| Site status and Announcement | The maintenance switch and the banner: the owners' switches, used only on purpose | not checked | `techteam@sahyadrischool.org` and `archives@sahyadrischool.org` (shared mailboxes) |
| Moderator mailbox (comments) | Approves or rejects reader comments | n/a | `techteam@sahyadrischool.org` and `archives@sahyadrischool.org` (shared mailboxes) |


## 3. Accounts and safety rules

- Have **at least two people with admin access** to GitHub, Firebase, the domain/DNS and the moderator mailbox. One person leaving must never lock the school out.
- Turn on **two-factor sign-in** on every account in the table above, especially any account that several people share. Write down (in the private checklist) where its recovery codes or recovery email are.
- **This repository is public.** Never put a password, token or private information in any file, commit message or issue. (Firebase's and EmailJS's "public" keys in `_config.yml` are meant to be public; the rules in Firebase are what protect the data.)
- The maintenance bypass in `_config.yml` is **disabled by default** (blank key). If someone deliberately enables it for a preview, the key is visible in the public repository and generated page source, so it is not security. Never use maintenance mode to protect confidential or unpublished content.
- A **personal access token** (given to a script or an AI assistant so it can change the repository) is as powerful as a password. Make it short-lived and **delete it the moment the job is done**: GitHub → Settings → Developer settings → Personal access tokens.
- Once a year, remove anyone who has left from GitHub, Firebase, the Drive folders and any other service.

## 4. What runs by itself

| What | When | What you will see |
|---|---|---|
| Build and publish | Every time anything is saved | The change is live within about two minutes. The build also checks internal links, images and scripts, and a failing check stops the publish |
| **Update CMS Activity Log** | Daily, scheduled for 03:00 UTC (08:30 IST) | A plain-text list of recent CMS edits in the CMS sidebar |
| **Update Commit Status** | Daily, scheduled for 18:30 UTC (midnight IST) | A list of recent builds and whether each went live, in the CMS sidebar |
| **External Link Check** | Mondays, 08:00 IST (02:30 UTC) | Checks links to *other* websites. If it finds trouble it opens (or reopens) a GitHub issue called "External Link Check". When everything is clean it stays quiet, or closes the issue if one was open |
| **Stale Content Check** | Mondays, 08:00 IST (02:30 UTC) | Opens a GitHub issue called "Stale Content" when a section (Newsletter, Activities, Photos, Videos, Krishnamurti) has had no new entry for longer than its limit (listed in `check_stale_content.py`). Only a reminder. It adds a comment only when the list of overdue sections changes; close the issue if a gap is expected (holidays). It closes itself once every section is current |
| **Broken Images Check** | Mondays, 08:00 IST (02:30 UTC) | Checks that every Google Drive picture used on the site actually loads for an ordinary visitor. If some do not, it opens a GitHub issue called "Broken Images" listing which page and field, and why (usually the Drive file is not shared "Anyone with the link can view"). Closes itself once everything loads; close it by hand if a gap is intended |
| **Yearly Checklist** | 1 June, 08:00 IST (02:30 UTC) | Opens a GitHub issue called "New school year checklist 2027–28" (the years change) that lists the tasks in section 6 below. Tick them off and close the issue. It reads the tasks from section 6, so edit the checklist there. It never opens the same issue twice |

Notes:
- The two daily pages can also be refreshed by hand with the buttons on the CMS **Actions** page, which is also where the link check, the stale-content check and the broken-images check can be started (use the last one after fixing a Drive sharing setting).
- **Who gets told.** Each weekly check ends its issue and comments with `cc @sahyadri-techteam`, so GitHub emails that account (`techteam@sahyadrischool.org`). It emails only when a check opens, changes or closes its issue, not every Monday, so silence means nothing has changed. To let more people see the reports: the simplest way is a forwarding rule in the techteam mailbox; or share that mailbox with them; or give a person write access to the repository and have them choose **Watch → Custom → Issues** on the repository page. The mention is the only route: the reports cannot be sent to an email address directly.
- GitHub often starts scheduled jobs **hours late**. That is normal; the page itself shows when it was really updated.
- A link-check report is **not always a real problem.** Other websites sometimes refuse automated visits. Open the link in your browser first; if it works, close the issue and move on.

## 5. When something goes wrong

| What you see | What to check |
|---|---|
| "I saved, but nothing changed" | Wait two minutes. Then look at the CMS sidebar → **Commit Status**, or the repository's **Actions** tab. If the newest build failed, the live site is still the old version; the failing change names the file. The usual cause is a typo in the top part of a post (between the `---` lines) or stray `{{` / `{%` characters in the text |
| The site shows the maintenance page | CMS → **Site status** → switch maintenance off |
| Images or thumbnails are missing | The Drive file ID is wrong, or the file is not shared "Anyone with the link can view" |
| Comments will not post, or Google sign-in fails | Firebase console: that sign-in is enabled and `connect.sahyadrischool.org` is an authorised domain, and that the **security rules** are published |
| No moderator emails arrive | Check the spam folder, then the EmailJS dashboard (account, sending quota) |
| Pages CMS says you cannot edit or sees no repository | That person's GitHub account needs write access to the repository; also try signing out and in |
| A browser warning about the certificate, or the whole site is down | `githubstatus.com`, then repo Settings → Pages (custom domain, HTTPS), then DNS with the domain administrator |
| An "External Link Check" issue appears | See section 4: open the links in a browser before worrying |
| A "Broken Images" issue appears | A picture shows as an empty box on the site. Open the file in Google Drive, Share, General access: "Anyone with the link" (Viewer); no redeploy needed. If the file was deleted, put the new file's ID in the entry in the CMS |
| A "Stale Content" issue appears | A section has had no new entry for a while; add content in the CMS, or close the issue if the gap is expected |

### If you are locked out of an account

Most lock-outs are a lost phone, a forgotten password or a person who left. **Do not make a new account to get round it:** the site is tied to specific accounts (the GitHub organization, the Firebase project, the moderator mailbox), and a new one would not have access.

Work through this in order and stop at the first step that works.

1. **Ask the other admin.** Section 3 says every service needs at least two admins. Anyone who is still signed in can add you back: GitHub organization admins at `github.com/orgs/Sahyadri-School/people`, repository admins under the repository's Settings → Collaborators, Firebase and EmailJS admins from their own settings pages. This fixes most cases within minutes.
2. **Use the recovery codes.** GitHub gave whoever turned on two-factor sign-in a set of recovery codes. They are kept in the private checklist (not in this repository, which is public). Enter one on the GitHub sign-in page where it asks for the authentication code. Each code works once.
3. **Use the account's own recovery page.**
   - **GitHub:** on the sign-in page choose "Forgot password?"; for a lost phone choose "Having problems with 2FA?" and follow it. GitHub may ask for a recovery code or a saved SSH key, and some cases wait several days for a manual check, so start early.
   - **Google accounts** (Firebase, Drive, the moderator mailbox, Analytics): `accounts.google.com/signin/recovery`. A school Google Workspace account can also be reset by the school's Google administrator, which is usually the fastest route.
   - **EmailJS and Pages CMS:** EmailJS has its own "forgot password" link. Pages CMS has no password of its own; it signs in with GitHub, so a Pages CMS problem is a GitHub problem.
4. **Ask the school's administrators.** The domain and DNS administrator can fix anything about the web address. The Google Workspace administrator can reset school Google accounts. Neither needs access to this repository.
5. **GitHub Support, as a last resort.** If every admin is locked out of the GitHub organization, contact GitHub Support (`support.github.com`) from an email address on the school's domain and explain that it is the school's organization.

While locked out, **the live site keeps working**: it is already built and hosted, and visitors notice nothing. Only edits, builds and comment moderation stop. The one deadline is the domain: if its renewal date passes during a lock-out, the site goes down, so check the renewal date in the private checklist first.

**After you are back in:**
- Turn on two-factor sign-in if it was off, download **new recovery codes**, and put them in the private checklist.
- Confirm there are still two admins on each service (section 3). If there is only one, add a second before doing anything else.
- Remove anyone who no longer needs access.

If you are stuck, do not guess-edit files. Ask the person who manages the repository.

## 6. Each school year (do this in June)

- [ ] **Year tabs (Newsletter, Activities, Videos, Photos, Krishnamurti):** nothing to edit. Each page builds its tabs from the dates of its entries (a school year runs June to May), so the new year's tab appears with its first entry. Just add that first entry and check the tab shows up. On the Krishnamurti page the `year` field is not needed; the one exception is older material that belongs to no single school year, which is given `year: "archive"` and sits in a tab at the end.
- [ ] **Profiles:** each profile carries an `academic-year` and a class label of the exact form `Student (Class N)`. Decide how the new year's profiles will be handled (see "Adding a Profile" in `CMS-GUIDE.md`) so the Profiles page groups people correctly.
- [ ] **Access review:** remove people who have left; add the new committee; confirm two admins everywhere (section 3).
- [ ] **Renewal dates:** check the domain and any paid plan in the private checklist.
- [ ] **Section owners:** update the "Who looks after each section" table in section 2 for the new year.
- [ ] **Update the private checklist** and this file, then hand the new committee this guide plus the two guides listed at the top.

## 7. Changing how the site looks or works

Editing posts and photos in the CMS is routine. Changing CSS, HTML or templates is different:

- A change that **fails to build** is harmless to visitors (the old site stays up). A change that **builds fine but looks wrong goes live immediately.**
- Before publishing a design change, look at it first: build the site on a computer (`README.md` → "Local development") or use a separate branch and pull request so someone else can look before it merges into `master`.
- Do not write `{%` or `{{` inside Liquid comments or in free text of a template; the template engine reads them even there, and one such slip once stopped the build.
- Keep this guide and the README up to date whenever something about the set-up changes.

## 8. Small known issues (as of December 2026)

- The weekly link check was set (October 2026) to ignore the "415" reply and to go slower, because it kept flagging working links on the school's main website. It can still occasionally report a link that is fine; open it in a browser before worrying.
