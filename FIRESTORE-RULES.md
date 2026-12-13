# Firestore security rules for the comments system

**The live rules are not stored in this repository.** They are published by hand in the Firebase console (project `comments-for-connect` → Firestore Database → Rules). Nothing here changes them. This file exists so that whoever takes over can (a) see what the rules must enforce, (b) keep a dated copy of the live rules, and (c) test them after any change.

## What the comment widget writes

Collection `comments` (see `_includes/firebase-comments.html` and `approve.html`). A new comment or reply has exactly these fields: text, pageUrl, uid, name, photoURL, createdAt (server time), editedAt (null until edited), deleted (false), approved (false), parentId (null for a top-level comment), likes (empty map), likeCount (0) and reactions (empty map). Check the widget's `addDoc` call for the exact list before changing anything below.

## What the rules must enforce

1. **Create:** only a signed-in person, with `uid` equal to their own, with exactly the fields above, `approved == false`, no likes or reactions, and a `pageUrl` on `connect.sahyadrischool.org`.
2. **Read:** anyone may read comments where `approved == true`. A signed-in person may also read their own unapproved comments (`resource.data.uid == request.auth.uid`). Nobody may read other people's unapproved comments. The widget's queries match this (approved comments for the page; the viewer's own pending ones).
3. **Edit text:** only the author, only while the comment is not approved. Setting `text` and `editedAt` is the whole change.
4. **Delete:** the author may mark their comment deleted (`text` emptied, `deleted: true`) at any time.
5. **Likes and reactions:** a signed-in person may only add or remove their own `uid` entry in `likes` and `reactions.<emoji>`, and `likeCount` may only move by one in step with that change.
6. **Approve:** only the moderator account (the address in `comments-moderator-email` in `_config.yml`, signed in with Google) may set `approved` to true.
7. **Everything else is denied**, including any other collection.

If the widget starts writing a new field or doing a new kind of update, the rules must change first, or visitors will see failures. Only the owner can publish rules.

## How to test after a change

In the Firebase console, open Rules → **Rules Playground** and try at least: a signed-out read of an approved comment (allowed), a signed-out read of an unapproved one (denied), a signed-in create with `approved: true` (denied), a create with another person's `uid` (denied), an edit of someone else's comment (denied), an author edit after approval (denied), and an approval by a non-moderator (denied). Then post a test comment on the live site and approve it from the email link.

## Copy of the live rules

Paste the current rules below whenever they are published, with the date and who published them. Never include keys or passwords (the rules contain none).

```
(not yet copied: open the Firebase console, copy the Rules text here, and add the date)
```
