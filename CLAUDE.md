# CLAUDE.md

Notes for Claude Code (or any assistant or new developer) working in this repository. Read this first. It records how the site is put together, how to change it safely, and the traps already hit here. **Keep it up to date:** if you learn something that would have saved an hour, add it.

## What this is

Sahyadri Connect (`connect.sahyadrischool.org`): a school's Jekyll site on GitHub Pages. Content is edited by students and staff in **Pages CMS** (configured by `.pages.yml`). Every push to `master` builds and goes live in about two minutes. **The repository is public.** The people who maintain it are mostly students who change every year, plus a teacher: explain changes in plain language and do not assume Git or Ruby knowledge.

Other documents: `README.md` (technical), `HANDOVER.md` (where everything lives, who owns what, what to do when something breaks, the yearly checklist), `CMS-GUIDE.md` and `CONTENT-GUIDE.md` (adding content).

## Ground rules

1. **`master` is live.** Make code, template and CSS changes on a branch and open a pull request; do not push them straight to `master` unless the user says so. Content edits reach `master` all day from the CMS (commits that say "via Pages CMS"), so fetch before you push and never overwrite a file someone else changed in the meantime.
2. **No secrets in the repo**, commit messages, issues or PR text. If you are given a personal access token, treat it as exposed when the task ends and tell the user to delete it (GitHub → Settings → Developer settings → Personal access tokens).
3. **Some things live outside the repo and you cannot change them:** the Firebase project and its Firestore security rules, EmailJS, DNS/Cloudflare, Google Drive files, the Analytics property. Tell the user exactly what to change there; do not guess.
4. **Ask before** switching the announcement banner or maintenance mode on or off (`_data/announcement.yml`, `_data/maintenance.yml`; they are the owners' switches), deleting content, or changing who has access. If you enable the banner to test it, do it only in your local copy.
5. **Verify, do not guess.** Several wrong diagnoses here came from reasoning about CSS or JavaScript instead of measuring it. Reproduce the problem first (real browser, the real page: computed styles, bounding boxes), fix it, then measure again. Say plainly what you could not test.
6. **Keep the documents honest:** update `README.md` / `HANDOVER.md` when behaviour changes, and update the comment header of any file you change.

## Build, test, check

- **Local preview:** `bundle install`, then `bundle exec jekyll serve` and open `http://localhost:4000` (CI uses Ruby 3.2).
- **CI** (`.github/workflows/ci.yml`, every push to `master`): `bundle exec jekyll build` (with `JEKYLL_ENV=production`), then `check_links.rb` (html-proofer on internal links, images and scripts, using `.htmlproofer.yml`). A failure blocks the deploy and the previous site stays live. **A change that builds but looks wrong goes live immediately.**
- **Weekly:** `check_external_links.rb` with `.htmlproofer-external.yml` checks links to other websites and reports through a GitHub issue; it never blocks anything. The script only passes on the options it names (today: `disable_external`, `allow_hash_href`, `ignore_urls`, `ignore_files`, `checks`, `ignore_status_codes`, `typhoeus`, `hydra`); a new key added to the YAML is silently ignored until the script passes it on.
- **Weekly:** `check_drive_images.py` (workflow `broken-images.yml`) keeps a "Broken Images" issue listing Drive image IDs that do not load for a signed-out visitor (usually a file not shared "Anyone with the link can view"); `--dry-run` prints the report without touching GitHub.
- **Every push** (advisory, never blocks): `check_content_metadata.rb` warns about malformed or repeated Drive IDs, two files in one collection that build to the same URL (e.g. two posts named `football-camp` overwrite each other), and article images with no `image_alt`.
- **Weekly:** `check_stale_content.py` (workflow `stale-content.yml`) keeps a "Stale Content" issue listing sections with no recent entry; limits are in the script, `--dry-run` prints the report without touching GitHub.
- **Schedule:** all three weekly checks run Mondays 08:00 IST (cron `30 2 * * 1`, UTC; runs can start late).
- **Yearly:** `yearly-checklist.yml` runs on 1 June 08:00 IST and opens "New school year checklist <years>" from section 6 of `HANDOVER.md` (`open_yearly_checklist.py`). Untested on the live schedule until June 2027; the create and skip paths were tested against a stub.
- **Tech team notification (no secrets):** the three report scripts end every issue body and comment with `cc @sahyadri-techteam` (constant `NOTIFY`), so GitHub emails that account. For reliable delivery that account should have repo access, a verified `techteam@sahyadrischool.org` email, and Watch → Custom → Issues. There is no SMTP email step (it was tried and removed: it needed an app password the school's Google account could not give); the GitHub mention is the only route.
- **Before a pull request:** build locally; open the changed pages in light and dark mode (the dark-mode switch toggles a `dark-mode` class on `<html>`) and at phone width; for layout problems read real measurements in a headless Chromium.

## Map of the repository

- Content collections: `_posts/` (newsletter), `_activities/`, `_profiles/` (each has its own page); `_videos/`, `_photos/`, `_kfi/` have `output: false` (they only feed the list pages `videos.html`, `photos.html`, `kfi.html`).
- Hand-edited pages that are **not** in the CMS: `geeth-gunjan.md`, `ninad.md`, `index.md`, and the templates.
- `_layouts/` (`base`, `page`, `post`, `profile`, `default`), `_includes/` (nav, header, footer, `firebase-comments.html`, `announcement.html`, `analytics.html`, ...), `assets/css/custom-styles.css` (all site CSS, numbered sections), `_data/` (maintenance and announcement switches).
- `.pages.yml` defines what the CMS shows (collections, the Site status and Announcement entries, the Actions buttons). `.github/workflows/` holds the build, the weekly link check, and two generators (`cms-activity-log.md`, `commit-status.md`; written by workflows, never hand-edit them).
- Images and PDFs are **Google Drive files shown by ID** (`lh3.googleusercontent.com/d/<id>`, `drive.google.com/thumbnail?id=<id>`); they must be shared "Anyone with the link can view".

## Traps already hit (each one cost real time)

**Templates and the build**
- Liquid reads `{%` and `{{` **everywhere in a file, including inside `{% comment %}` blocks and HTML comments.** Prose containing them once broke the production build. Write "a Liquid tag" instead.
- A file at the repository root without front matter is published as a raw file. Put documents and generated files in `exclude:` in `_config.yml`. Non-HTML files that should be output (`site.webmanifest`, `maintenance-status.json`) need `layout: null` or the page layout wraps them in HTML.
- **Renaming a post, activity or profile changes two things:** its address (built from the file name, not the title) and the key of its comment thread (comments are stored under the page address). Add `redirect_from:` with the old address (the `jekyll-redirect-from` plugin makes the old link forward) and `comments_path:` with the old path (read in `_includes/firebase-comments.html`) to its front matter. Check for another file that already builds to the new address (the weekly audit warns). Cannot check Firestore from here, so assume a page may have comments.
- Newsletter, Activities, Videos, Photos and the Krishnamurti page all build their year tabs automatically from each entry's `date` (an academic year runs June to May). On the Krishnamurti page, an entry's `year` front matter field is otherwise unused — it only matters as an explicit override, set to the literal string `"archive"`, for older material that isn't tied to one specific academic year (see `kfi.html`).

**CSS and behaviour**
- The theme rule near the top of `custom-styles.css` (`body, p, div { color: #404040; font-weight: 300 !important; ... }`) matches every `<div>` **directly**, so it beats any colour merely inherited from a parent. A new component must set colour and weight on its own elements (this made the banner text and the comment name unreadable in dark mode).
- `position: sticky` only moves inside its parent's box (a wrapper exactly as tall as the sticky child leaves it no room), and `overflow-x: hidden` on `html` or `body` breaks sticky; the site uses `overflow-x: clip`.
- The navbar is `position: fixed` and **changes height**: about 109px at the top of the page and 69px once scrolled 50px on screens 1200px and wider (a padding transition). Anything positioned against it has to follow. `ResizeObserver` watches the content box by default and misses padding changes, so observe with `{ box: 'border-box' }`.
- `getAttribute()` returns decoded text; putting it back through `innerHTML` re-parses it as markup. Build DOM with `createElement` / `textContent`.
- An accessibility run (axe-core) on the live pages once reported a 404 for `/posts/pygment_highlights.css`. It was the tool, not the site: axe re-fetches `@import`ed stylesheets and resolves them against the page address. A plain browser asks for `/assets/css/pygment_highlights.css` and gets 200. Check with a request log before "fixing" such a finding. The December 2026 axe run (WCAG 2 A/AA, 8 pages x desktop/phone x light/dark) is clean after the fixes in section 39 of `custom-styles.css`; re-run it after big visual changes.
- Anything stored in Firestore can be written by any signed-in visitor (the rules decide how much). Escape every value and only turn a stored URL into a link after checking its scheme (`approve.html` does this).

**Automation and the CMS**
- `.pages.yml` is validated strictly by Pages CMS: select options are `{ value, label }` objects, and unknown keys are rejected. Buttons on the Actions page start workflows that must accept the `payload` input.
- In workflows: use `git status --porcelain` to detect changes (`git diff --quiet` ignores new, untracked files); if a push is rejected because someone else pushed, `git reset --hard` to the remote and regenerate (a rebase conflicts on the generated file); cron times are UTC and runs often start hours late; a workflow cannot be started by a commit made with the default `GITHUB_TOKEN`.
- Pushing straight to `master` while editors work: the CMS commits constantly, so a stale checkout will be behind. Re-fetch right before you push.

## Comments system (Firebase)

The widget is `_includes/firebase-comments.html`; moderation is `approve.html`, opened from an email link. The **Firestore security rules are not in this repository** (`FIRESTORE-RULES.md` lists what they must enforce and has a slot for a dated copy); they are published in the Firebase console (project `comments-for-connect`). What the rules assume of the widget: a new comment has exactly the fields the widget writes, starts unapproved with no likes or reactions, and its `pageUrl` is on `connect.sahyadrischool.org`; likes and reactions only change the signed-in person's own entry; authors can edit their text only until it is approved, and can delete at any time; only the moderator account approves. **If you change what the widget writes, the rules must change with it, and only the user can publish them:** write the new rules out in full and explain how to test them.

## Newsletter signup (EmailJS) — currently disabled, as of October 2026

A "notify me about new issues" form, `_includes/newsletter-signup.html`. **Not currently included anywhere** (the `{% include %}` call was pulled from `posts.md`, where it used to sit at the bottom of the page) — nothing is deleted, so re-adding it is a one-line change, but it is off the live site until the items below are sorted out:

- **A real EmailJS misconfiguration was found and not yet fixed:** the signup template's Auto-Reply was linked to the comment-moderation template (`Pending Comment`) instead of a real signer-facing confirmation, so every signup also fired a broken, blank "comment awaiting approval" email. The account can't create a third template to hold a proper confirmation, so the intended fix (not yet applied in EmailJS) is to make the signup template itself send straight to `{{email}}` with the confirmation wording, Bcc `comments-moderator-email`, and remove the Auto-Reply link entirely — one template, one send, no linking.
- **No subscriber database and no automatic bulk send exist.** The owner wants a real one: emailing everyone automatically when a new issue is published. The RSS feed (`/feed.xml`) is ready for this (already live, updates automatically), but the owner's Mailchimp account doesn't appear to expose an RSS-to-email feature on its current plan (searched its template gallery for "rss", "blog" and "updat*", found nothing relevant). Zapier (RSS trigger → Mailchimp send) was the suggested fallback, not yet set up. Whatever is decided, the signup form will also need to feed subscribers into that tool's real list (Mailchimp's embedded-form POST endpoint, not its API key, to avoid a secret in client-side code) — today it only emails `comments-moderator-email` once per signup, which no bulk tool can read as a list.

Until both are resolved, treat this feature as unfinished: re-enabling the include without fixing the EmailJS misconfiguration above would go live with the same broken auto-reply bug.

## Known open items (as of December 2026)

- The newsletter signup form is still off (see above).
- Content is stale in some sections: Krishnamurti and Activities have had no new entries for about a year and nine months respectively, and the Newsletter has nothing after 22 September 2026. This needs the CMS owners, not a code change.
- Saved for later (suggested December 2026, not started; each needs the owners):
  1. GitHub access: keep at least two owners of the Sahyadri-School organization and store their 2FA recovery codes where the next team can find them; add an "if you are locked out" section to `HANDOVER.md`.
  2. Google Drive ownership: all images and PDFs are Drive files; if the owning account is deleted they vanish. Move them to a shared drive owned by a school account.
  3. Name a person responsible for each section (Newsletter, Activities, Photos, Videos, Krishnamurti) in `HANDOVER.md`; the Stale Content issue is only useful if someone acts on it.
  4. Finish the newsletter signup (EmailJS fix and bulk-send choice, see above).
  5. Copy the live Firestore rules into `FIRESTORE-RULES.md` (it has an empty slot for them; they can only be read from the Firebase console).
  6. Comment moderator is a single mailbox (`comments-moderator-email` in `_config.yml`, also the EmailJS recipient, and the only account the Firestore rules let approve comments). If that mailbox is closed or its user leaves, comments pile up unapproved. Make it a shared school-owned mailbox. This needs three changes: the Firestore rules (owner, in the Firebase console; write the exact rule change out when asked), the EmailJS recipient, then the one line in `_config.yml`. The address is public in the repo because `approve.html` needs it; the rules are the real protection.
- Not yet proven in real use (check when each first happens):
  - The Monday 08:00 IST runs of the three weekly checks (first on 14 December 2026) and the `cc @sahyadri-techteam` email reaching the techteam inbox for a changed report (a manual comment on the Stale Content issue did arrive; a real report has not yet).
  - The two new CMS buttons (stale content, broken images) on the Pages CMS Actions page.
  - The yearly checklist workflow on 1 June 2027.
  - The comment box with a signed-in account (labels, pressed state, spoken confirmation), and whether the four renamed posts (`freshers-eve-2025`, `friendships-day`, `editors-note`, `new-years-eve`) still show their old comments.
- The maintenance bypass key in `_config.yml` is blank (disabled). If someone sets one, it is public; it only lets someone preview the site during maintenance.
