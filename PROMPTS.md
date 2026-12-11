# PROMPTS.md — AI Usage Log

This file is the record of AI use on this codebase. At the end of every
agent session, direct the agent to write the session log with this prompt:

> Append a session log to PROMPTS.md at the repo root, under today's date,
> newest entry at the top. Record every prompt I gave you this session, in
> order, including any corrections. End the entry with a short summary:
> the outcome, any places where I deviated from a recommended answer or
> asked follow-up questions, and anything that went sideways.

Two rules:

- Entries are added only by that prompt, never unprompted.
- New entries go at the top. Never rewrite or delete an old entry — the
  log is part of your work, and an honest log of a session that went
  sideways is worth more than a tidy one.

Each entry has this shape:

    ## YYYY-MM-DD — <one-line summary>

    ### Prompts
    1. ...

    ### Summary
    - **Outcome:** what was built and what was kept
    - **Deviations:** recommendations overridden, follow-up questions asked
    - **Sideways:** failures, wrong turns, and how they were caught

## 2026-12-11 — Phase 14 (demo seed command) implemented

### Prompts
1. `/implement @prd/community-wiki.md @plans\community-wiki.md Implement Phase 14.`
2. (Answered: "Skip TDD (Recommended)".)
3. (Pasted a traceback from running `seed_demo`:
   `EntryType.DoesNotExist: EntryType matching query does not exist.`)
4. "Which command after DEBUG=False?"
5. "Looks like everything works."
6. (Answered: append PROMPTS.md "Yes", and commit and push "Yes".)

### Summary
- **Outcome:** Added the `seed_demo` management command
  (`wiki/management/commands/seed_demo.py`). It refuses to run with `DEBUG`
  off or when the demo accounts already exist. In one transaction it creates
  one account per tier (password `demo-password-123`), a second Scribe, and a
  Scribe who is deleted at the end to show "(former member)". It also creates
  15 live entries and one soft-deleted entry. Together they include same-name
  variants, authors, linked and free-text creators, infoboxes, Markdown bodies
  with cross-links, and 2–4 backdated revisions per live entry. Added 7 tests
  in `wiki/tests/test_seed_demo.py` and a "Demo data" section in the README.
  The full suite (342 tests) and Ruff passed before the follow-up fix; the
  seed tests and Ruff passed after it.
- **Deviations:** None; the recommendation to skip TDD was accepted. Asked a
  follow-up question about which command to run for the `DEBUG=False` check
  (the same `seed_demo` command).
- **Sideways:** The first real run failed because the suggested `manage.py
  flush` also empties the four starting entry types, which the data migration
  had created, and migrations don't run again. The tests missed it because the
  test database keeps the migration's types. Fixed by having the command
  recreate any missing starting types from the migration's list, with a test
  that deletes every type first. The flush also removed the user's superuser,
  so it had to be created again. Line-length lint errors in the sample text
  were handled with a file-level `noqa: E501` instead of splitting the prose.

## 2026-12-11 — Phase 13 (account soft delete and former members) implemented

### Prompts
1. `/implement @prd/community-wiki.md @plans\community-wiki.md Implement Phase 13.`
2. (Answered: "Yes, TDD (Recommended)".)
3. "go ahead"
4. "In /admin/, it says cannot delete, but it only says entry. It doesn't say
   which entries."
5. "continue"
6. (Answered: append PROMPTS.md "Yes", and commit and push with the title
   "Implemented Phase 13".)

### Summary
- **Outcome:** Added soft delete for accounts: `deleted_at`/`deleted_by` on the
  user (migration 0003), the `can_delete_user` helper, `delete_user` and
  `restore_user` services that write audit records, and a confirmed HTMX
  Delete button on non-Archivist rows of the Members page. The admin gained a
  "deleted" filter and a superuser-only restore action, and only the superuser
  can delete permanently. A shared `templates/user_name.html` snippet marks
  deleted members "(former member)" on entry pages and the manage-authors page.
  Taken usernames now say "already in use". TDD covered three behaviors
  (`can_delete_user`, `delete_user`, admin restore); all three implemented the
  behavior. The full suite (335 tests) and Ruff passed before the follow-up fix.
- **Deviations:** None; the TDD recommendation was accepted. Flagged for the
  user: result cards show no member names, so nothing is marked there, and
  accounts (unlike entries) can be permanently deleted without first being
  deleted in the app.
- **Sideways:** Exploring the code turned up a bug this phase would expose:
  the creator picker left out inactive users, so editing an entry silently
  dropped a deleted member's creator credit. The edit form now keeps current
  creators. In manual testing, the user found that the admin's permanent-delete
  page for a poster said only "no permission to delete: entry" without naming
  the entries. Django checks delete permission before protection, and live
  entries can't be deleted in the admin. Fixed by overriding
  `get_deleted_objects` so the protected list (each entry by name) shows. The
  original test had missed this because it used only a soft-deleted entry.

## 2026-12-11 — Phase 12 (account settings and password reset) implemented

### Prompts
1. `/implement @prd/community-wiki.md @plans\community-wiki.md Implement Phase 12.`
2. (Answered: "Skip TDD (Recommended)".)
3. "Looks good"
4. (Answered: append PROMPTS.md "Yes", and commit and push with the title
   "Implemented Phase 12".)

### Summary
- **Outcome:** Added an account settings page (`/accounts/settings/`) for
  changing the username and email, where a new email requires the current
  password and taken usernames/emails give clear field errors. Wired up
  Django's password reset views under the `accounts:` namespace with themed
  pages and a custom console email. The navbar's "Change password" link became
  "Settings" and the login page gained "Forgot your password?". 15 new tests;
  the full suite (285 tests) and Ruff pass.
- **Deviations:** None; the TDD recommendation was accepted. Travelers were
  allowed to reach the settings page (the plan says "any signed-in member"),
  flagged to the user for review.
- **Sideways:** A test caught that `UpdateView` put the edited account into the
  template context as `user`, hiding the signed-in user, so the navbar showed a
  rejected username after a failed save. Fixed by setting
  `context_object_name = "account"`.

## 2026-12-11 — Phase 11 (in-app entry type management) implemented

### Prompts
1. `/implement @prd/community-wiki.md @plans\community-wiki.md Implement Phase 11.`
2. (Answered: "Skip TDD (Recommended)".)
3. "In /admin/, the Permanently delete selected deleted entries, doesn't delete the deleted
   entries."
4. "continue"
5. (Answered: append PROMPTS.md "Yes", and commit and push with the title
   "Implemented Phase 11".)

### Summary
- **Outcome:** Archivists now have in-app entry type pages: a list (icon, name, fixed slug,
  suggested labels, live entry count linked to the browse filter, plus deleted ones counted
  separately), add, edit (rename, labels, icon) and delete. The slug stays fixed on rename.
  A type used by any entry, soft-deleted ones included, can't be deleted: the confirmation page
  explains why and offers "Rename instead", and a forced POST is refused with an error toast.
  Names are unique regardless of letter case. Archivists get a "Types" link in the navbar.
  21 new tests; 270 in all passing.
- **Deviations:** None from recommendations; TDD was skipped as recommended, since the model
  rules already existed and were tested.
- **Sideways:** During manual checks the user found a bug from Phase 9: the admin's bulk
  "Permanently delete selected deleted entries" action never deleted anything. Django's
  confirmation page always posts the action name `delete_selected`, which the admin had
  removed, so "Yes, I'm sure" did nothing. Its test had skipped the confirmation page and
  so passed. Fixed by registering the action under the name `delete_selected`; the test now
  submits the action name the real confirmation page contains, and fails without the fix.
  The first fix unpacked the action as a tuple, which Django 6.1 warns about, so it was
  switched to `dataclasses.replace`.

## 2026-12-11 — Phase 10 (browse and search) implemented

### Prompts
1. `/implement @prd/community-wiki.md @plans\community-wiki.md Implement Phase 10.`
2. (Answered: "Yes, use TDD (Recommended)".)
3. "yes, go ahead with all three. Save the test suite for the end or only where necessary.
   This project is taking forever."
4. "So, the icons looks a litte odd being horizontal now."
5. "Try swapping the image to the right side."
6. "I prefer this, because it is consistent with the entry pages."
7. (Answered: append PROMPTS.md "Yes, append it", and commit and push with the title
   "Implemented Phase 10".)

### Summary
- **Outcome:** The root URL (still named `home`) is now `EntryListView`, a single browse and
  search page driven by the query string: text search across name, summary, infobox and body
  with name matches first, a type filter (by type slug), an exact case-insensitive username
  filter with role (any, poster, author, creator) that lists each entry once, four sort orders
  (edited or created, newest or oldest), and 20 results per page with pager links that keep
  every filter (`{% querystring %}`). HTMX refreshes only the results partial on typing (300 ms
  delay) or filter changes and pushes the URL; history restores get the full page, and the
  response varies on `HX-Request`. Cards show a lazily loaded image or type icon, name, type
  badge and summary. The placeholder `HomeView` and `home.html` were removed. Three behaviors
  were built test-first (name-first ordering, username + role, pagination keeping filters);
  18 new tests, 248 in all passing.
- **Deviations:** None from recommendations. The user asked to keep test runs to a minimum, so
  per-cycle regression runs were skipped and the full suite was run once. During manual checks
  the user found the icons odd in the wide card image strip; cards were changed to a side
  layout with a 4:5 picture frame, first on the left, then, at the user's request, on the
  right to match the entry page.
- **Sideways:** Nothing significant; the first card design (a short, wide picture strip) didn't
  suit icons and was redone after the user's feedback.

## 2026-12-10 — Phase 9 (entry soft delete and admin recovery) implemented

### Prompts
1. `/implement @prd/community-wiki.md @plans\community-wiki.md Implement Phase 9.`
2. (Answered two questions: "Use TDD (Recommended)", and for which entries the superuser can
   permanently delete, "Deleted only (Recommended)".)
3. "Approved, speed through them."
4. "1. Old URL shows non-stylized 404. I think everything else is good."
5. "Yes to both, title "Implemented Phase 9"" (Append PROMPTS.md, and commit and push.)

### Summary
- **Outcome:** The poster (Scribe and above) or an Archivist can delete an entry from a new
  Delete button and confirmation page; `Entry.soft_delete` records who and when, and the entry
  then returns 404 everywhere. In the admin, entries have a "Deleted" filter, a superuser-only
  restore action and a "Permanently delete selected deleted entries" action; live entries can't
  be permanently deleted (two-step rule). Each entry's admin page links to its revisions. A new
  read-only Revision admin can restore exactly one revision (`Revision.restore`, which writes a
  new revision with its content, image, creators and authors) and lets the superuser delete
  revisions. Permanent deletes of entries or revisions remove, after commit, only image files
  no entry or revision still uses. Three behaviors were built test-first (soft delete hides the
  entry, permanent delete removes only unused images, revision restore writes a new revision).
- **Deviations:** None from recommendations. The user asked about the unstyled 404 during
  manual checks; it was Django's DEBUG-mode page, and the themed 404 shows only with DEBUG off.
- **Sideways:** A revision inline on the entry admin broke creating entries in the admin (the
  form then required inline management data); replaced with a read-only list of links. Django
  6.1 warned about the old `get_actions` signature and needed an `index` field in action-test
  POSTs. A scripted template edit silently failed because Python's default Windows encoding
  (cp1252) didn't match the emoji; a failing test caught it and it was redone as UTF-8.

## 2026-12-10 — Phase 8 (edit conflicts and the duplicate-name warning) implemented

### Prompts
1. `/implement @prd/community-wiki.md @plans\community-wiki.md Implement Phase 8.`
2. (Answered two questions: "Use TDD (Recommended)", and for saving again after a conflict,
   "Allow it (Recommended)".)
3. "Approved, speed through them."
4. "First, what was the verdict for the three behavior tests?"
5. "No, just give the verdict after all three are finished from now on. Only pause if one
   doesn't implement behavior and only passes the test."
6. "The toast for the paranthetical hint disappears too quickly to read. Other than that, looks
   good."
7. "How hard would it be to move the toasts to the left side of the screen, so they don't cover
   the nav bar on the right?"
8. "Go with bottom-right. I'll see if I like it."
9. "Much better. It doesn't get in the way anymore."
10. "Yes to both, title "Implemented Phase 8"" (Append PROMPTS.md, and commit and push.)

### Summary
- **Outcome:** A new `EntryEditForm` carries the revision number the editor started from in a
  hidden `base_revision` field. If the entry has a newer revision on save, the save is refused,
  no revision is written, the user's text is kept, and an error names who saved in the
  meantime, with a link to open the latest version in a new tab. The returned form counts as
  based on the latest revision, so the merged text can be saved from it. A missing number
  counts as 0, so a doubtful save is refused. `Entry.current_revision_number()` was added and
  is also used by `save_revision`. Saving an entry whose name matches another (case-insensitive,
  deleted entries ignored) succeeds and shows a warning toast naming the other entry's type and
  poster; on edit it appears only when the name changed. Warning and error toasts now stay
  until clicked, and all toasts moved to the bottom-right corner. Three behaviors were built
  test-first (stale save refused, re-save after a conflict, non-blocking same-name warning).
  213 tests pass, Ruff is clean.
- **Deviations:** No recommendations were overridden. The user asked for the TDD verdicts after
  the agent skipped the per-behavior pause, then changed the TDD pacing: give all verdicts
  together at the end, and pause only if a test passes without implementing the behavior. After
  manual testing the user asked for the same-name toast to stay longer and for the toasts to
  move off the navbar; the agent recommended bottom-right over top-left, and the user chose it.
- **Sideways:** The behavior 2 test passed on its first run, because its code was written with
  behavior 1; the agent removed that line briefly to confirm the test then failed, and restored
  it. The existing edit-test helper had to send the current revision number, since saves
  without one are now refused. The agent skipped the per-behavior verdict pause that the saved
  TDD pacing preference asked for. `python` is not on the PATH again (fixed with
  `uv run python`), and the wiki test run timed out in the foreground and was run in the
  background.

## 2026-12-10 — Phase 7 (editing and author management) implemented

### Prompts
1. `/implement @prd/community-wiki.md @plans\community-wiki.md Implement Phase 7.`
2. "Go ahead." (Answered the TDD question, accepting the recommendation to use TDD.)
3. "Yes." (Approved the three TDD behaviors.)
4. "Yes, continue to Behavior 2."
5. "Yes, continue to Behavior 3."
6. "Yes, finish the rest of Phase 7."
7. "Could you explain that last one a bit more?" (About manual-verification step 9, checking
   revisions in the admin.)
8. "I'll test this one later, when that feature is done."
9. "Yes, append PROMPTS.md."

### Summary
- **Outcome:** `accounts/permissions.py` gained `can_edit_entry` (Archivists, or a Scribe-or-above
  poster or author), `can_delete_entry` and `can_manage_authors` (Archivists, or a
  Scribe-or-above poster), with template filters. Tiers are checked on every call, so demotion
  removes rights and re-promotion restores them. New pages: the edit page (`entries/<pk>/edit/`,
  sharing the create form through `EntryFormMixin`, writing a full revision on every save) and
  the manage-authors page (`entries/<pk>/authors/`) with an HTMX search-as-you-type picker.
  `Entry.author_candidates()` limits both the search and the add action to active Scribes and
  above who are not the poster or already authors. Each author add/remove writes a revision and
  shows a toast; demoted authors stay listed with a "no edit rights" badge. The entry page shows
  only the Edit and Manage authors buttons the user may use, and its footer gained the "Edited"
  column (three newest, "Show N more") and the "Authors" column (poster first with a badge).
  The delete helper is ready, but delete buttons wait for Phase 9. Three behaviors were built
  test-first (edit rights, revision on edit, author eligibility). 209 tests pass, Ruff is clean.
- **Deviations:** No recommendations were overridden. The agent first proposed four TDD
  behaviors, then cut to three (the skill's limit) and tested the delete and manage-authors
  helpers normally. The user asked for more detail on manual-verification step 9 and chose to
  test revisions later, once the Phase 9 revision admin exists.
- **Sideways:** Manual-verification step 9 told the user to view revisions in the admin, but
  revisions are not registered there until Phase 9; the agent caught this when asked to explain,
  corrected it, and offered a Django shell check instead. The first scripted edit failed
  because `python` is not on the PATH (fixed by using `uv run python`). The edit page initially
  lacked the infobox pre-fill data the shared form template needs; it was moved into a shared
  mixin before testing. The full suite (about four minutes) first timed out in the foreground
  and was run in the background.

## 2026-12-10 — Phase 6 (images) implemented

### Prompts
1. `/implement @prd/community-wiki.md @plans\community-wiki.md Implement Phase 6.`
2. (Answered the TDD question: "Yes, use TDD (Recommended)".)
3. "I approve of the behavior tests. Speed through them. Check they go red, make them green, and
   pause after each behavior to give me the verdict."
4. "yes, move on to behavior 2"
5. "yes, move on to behavior 3"
6. "For superuser, should we add the ability to delete old images with the addition of deleting
   revisions?"
7. "yes, go with option 1 and add it to Phase 9"
8. "Is the image meant to fit the rectangle when it is used as a default?"
9. "go with option 1"
10. "I think it is good now."
11. (Answered the finish questions: append PROMPTS.md; commit and push as "Implemented Phase 6".)

### Summary
- **Outcome:** Entries have one optional image and entry types have a default icon (set in the
  admin until Phase 11). `wiki/images.py` adds `UploadedImageField`, which accepts only real
  JPG, PNG, WebP and GIF files (Pillow checks the content, not just the name) up to the
  `MAX_IMAGE_SIZE` setting (default 2 MB), with clear field errors in both the app and the
  admin. Each revision records a reference to the entry's image file; replaced files are kept.
  The sidebar uses a reusable `entry_image.html` partial: the entry's image fills the box, else
  the type icon is shown small and centered with the type name, else a generic placeholder.
  Media is served locally in development and git-ignored; tests upload to a temporary folder.
  Pillow was added. Three behaviors were built test-first (format check, size limit, replaced
  image kept and referenced by the older revision). 136 tests pass, Ruff is clean.
- **Deviations:** No recommendations were overridden. The user asked whether the superuser
  should be able to delete old images along with revisions. Agreed on deleting a revision's
  image file only once no other revision or entry references it, built in Phase 9; the plan's
  Phase 9 and the PRD were updated. The user asked whether the default type icon should fill
  the image box; it stays small and centered (as in the prototype), and the type name caption
  from the prototype was added under it.
- **Sideways:** The full test suite now takes about two minutes, so it was run in the
  background; slow password hashing in test users was noted as a possible later speed-up.
  Behavior 3's test showed that keeping old files needed no code (Django's storage never
  overwrites or deletes them); only the revision's image reference was missing.

## 2026-12-10 — Phase 5 (Markdown body, infobox and table of contents) implemented

### Prompts
1. `/implement @prd/community-wiki.md @plans\community-wiki.md Implement Phase 5.`
2. (Answered the TDD question: "Yes, use TDD (Recommended)".)
3. "I approve of the behavior tests. Speed through them. Check they go red, make them green, and
   pause after each behavior to give me the verdict."
4. "yes, move on to behavior 2"
5. "yes, move on to behavior 3"
6. "yes, continue with the rest of Phase 5"
7. "What was this: <script>alert('x')</script>**Bold** and __also bold__ meant to do?"
8. "continue, everything checks out in the browser"
9. (Answered the finish questions: append PROMPTS.md; commit and push as "Implemented Phase 5".)

### Summary
- **Outcome:** Added `wiki/rendering.py`. `render_body()` renders the body with markdown-it-py
  (CommonMark, single line breaks kept), gives every heading a unique anchor id, returns a
  table of contents, and sanitizes the HTML with nh3 (ids allowed on headings only).
  `parse_infobox()` turns "Label: value" lines into rows with inline-Markdown values and other
  lines into notes. The entry page now has a Contents box, a styled Markdown body
  (`.entry-body` CSS ported from the prototype), and a sticky sidebar whose infobox table puts
  the creator row first. On the create form, choosing a type pre-fills an empty (or untouched)
  infobox with the type's suggested labels, and a collapsible "Formatting help" note explains
  the differences from Discord. Three behaviors were built test-first (safe Markdown with kept
  line breaks, heading anchors + contents list, infobox parsing). 122 tests pass, Ruff is clean.
- **Deviations:** No recommendations were overridden. Two small rules were added beyond the
  PRD: infobox labels with no value are hidden (so untouched pre-filled labels don't show), and
  a colon only separates a label when a space follows it (so bare URLs stay notes). The user
  asked what the manual-test line `<script>alert('x')</script>**Bold** and __also bold__` was
  for. It was meant to test script stripping and `__bold__`. Checking it showed that a line
  *starting* with an HTML tag is treated as a raw HTML block in CommonMark, so the Markdown
  after the script showed literally. The script was still stripped, and the test steps were
  corrected to put the two parts on separate lines.
- **Sideways:** `mdit-py-plugins` was installed for heading anchors, then removed once the
  headings were walked directly (which also built the contents list). An inline `python` edit
  failed again because only `uv run python` is on PATH; it was redone with the Edit tool. Ruff
  flagged a model method placed before `save()` and reformatted quoting in the new tests. The
  old page test that expected the infobox as plain text was updated to expect a table row.
  At the finish, the PROMPTS.md edit failed (wrong indentation in the matched text) while the
  commit ran in parallel, so "Implemented Phase 5" was pushed without this log entry; it was
  added afterwards.

## 2026-12-10 — Phase 4 (creating entries, with revisions) implemented

### Prompts
1. `/implement @prd/community-wiki.md @plans\community-wiki.md Implement Phase 4.`
2. (Answered the TDD question: "Yes, use TDD (Recommended)".)
3. "Side question. Superuser can delete revisions, right?"
4. "Since only superuser can access /admin/, we can probably allow deletion through there. A
   failsafe for data that MUST be removed. I approve of the behavior tests. Speed through them.
   Check they go red, make them green, and pause after each behavior to give me the verdict."
5. "continue"
6. "continue"
7. "I think it works."
8. (Answered the finish questions: append PROMPTS.md; commit and push as "Implemented Phase 4".)

### Summary
- **Outcome:** Added the Revision model (a full content copy, including the creators and authors
  lists) and `Entry.save_revision()`, which numbers revisions and sets the last-updated time.
  Scribes and above can create entries at `/entries/new/`. The poster is set from the logged-in
  user, the entry and Revision 1 are saved in one transaction, and a successful save shows an
  "Entry saved." toast. The at-least-one-creator rule is a form mixin shared by the app and admin
  forms, with inline errors and a top-of-form summary (`templates/form_errors.html`). Admin saves
  also write revisions. Added a `can_create_entry` helper and filter for a "+ New entry" navbar
  button, and the footer's Created column. Three behaviors were built test-first (create-page
  access by tier, poster + Revision 1 snapshot, the creator rule). 112 tests pass, Ruff is clean.
- **Deviations:** The PRD only allowed the superuser to view and restore revisions. When asked,
  the recommendation was to keep revisions read-only, but the user chose to let the superuser
  delete revisions in the admin as a failsafe. This was recorded in the PRD and in Phase 9 of
  the plan. The user also asked for TDD to run without stopping to approve each test, pausing
  only for a verdict after each behavior.
- **Sideways:** An inline `python` edit failed because only `uv run python` is available; it was
  redone with the Edit tool. The creator-rule test first found its message 3 times instead of 2,
  because a static hint under the form used the same words; the hint was reworded, and the test's
  assertions were unchanged. Ruff flagged `fields = "__all__"` on the admin form, which was
  replaced with an explicit list.

## 2026-12-10 — Phase 3 (entry types and the read-only entry page) implemented

### Prompts
1. `/implement @prd/community-wiki.md @plans\community-wiki.md Implement Phase 3.`
2. (Answered the TDD question: "No, write tests after (Recommended)".)
3. "The 404 is not themed."
4. "It works now, continue. Make a note in the README."
5. (Answered the finish questions: append PROMPTS.md; commit and push as "Implemented Phase 3".)

### Summary
- **Outcome:** Added the `wiki` app with the EntryType model (slug fixed at creation) and the
  Entry model (soft-delete fields, a default manager that hides deleted entries, and an
  `all_objects` manager). A data migration seeds Character, Location, Item and Ability with
  suggested labels. Both models are in the admin, which sets the poster automatically. The entry
  page follows variant A, with breadcrumbs, a type badge, the summary, a Copy link button and a
  sticky infobox sidebar; the body and infobox show as escaped plain text for now. `/entries/<id>/`
  and outdated slugs redirect with a 301. Added themed 403 (naming the required tier), 404 and
  standalone 500 pages. 27 new tests; 90 pass in total; Ruff is clean. The README now explains setup
  and how to view the error pages.
- **Deviations:** None; the recommended no-TDD option was chosen. Image and icon fields were left
  for Phase 6, and the at-least-one-creator rule for the Phase 4 form.
- **Sideways:** Ruff's Django model-ordering rule flagged the manager order; fixed with
  `default_manager_name`, and the uncommitted initial migration was regenerated rather than adding a
  second one. During manual testing the 404 looked unthemed: `.env` had `DEBUG=True`, which shows
  Django's debug page, and with `DEBUG=False` the dev server stops serving CSS. Running with
  `--insecure` fixed it; no code change was needed, and the steps were documented in the README.

## 2026-12-10 — Phase 2 (Archivist approval and tier management) implemented with TDD

### Prompts
1. `/implement @prd/community-wiki.md @plans\community-wiki.md Implement Phase 2.`
2. (Answered the TDD question: "Yes, use TDD (Recommended)".)
3. "yes, approved" (approved the three TDD behaviors)
4. "yes, approved" (approved the `can_change_tier` test as the definition of correct)
5. "For the next two, just speed through them. Check they go red, make them green, and pause after each behavior to give me the verdict."
6. "yes, go ahead with behavior 3"
7. "yes" (go ahead with the remaining tests, admin audit logging and Ruff)
8. "A few issues. The counter is always 1 more than it should be. Having both a set tier and approve buttons seem redundant. One or the other."
9. (Answered the tier-control question with "Other": "Set tier only is likely enough. We only needed to set the tier. That is approval.")
10. "Looks better now."
11. (Answered the finish questions: yes, append PROMPTS.md; yes, commit and push.)

### Summary
- **Outcome:**
  - TDD covered three behaviors, each taken red then green:
    1. The `can_change_tier` permission helper, tested as a full table of actor tier against target tier, plus self-changes, superusers and inactive users.
    2. The `change_tier` service, which writes exactly one `AccountAuditLog` record per change and none when refused or when the tier doesn't change.
    3. The HTMX tier endpoint, which returns the updated row plus an out-of-band toast.
  - The rest was built normally:
    - an Archivist-only Members page (pending Travelers listed first)
    - a navbar pending-count badge that also updates live after a change
    - `HtmxMessagesMiddleware`, toasts in `base.html`, and `assets/js/app.js` (auto-dismissing toasts, error toasts for HTMX response and send errors, and a confirm before promoting to Archivist)
    - a pinned local copy of HTMX 2.0.4
    - a read-only, filterable audit log in the admin, with admin tier edits audit-logged too
  - 63 tests pass and Ruff is clean. The user checked the site in the browser.
- **Deviations:**
  - The user asked to speed through TDD behaviors 2 and 3, with only a verdict pause after each.
  - The user rejected my recommendation to split controls by row (Approve buttons on pending rows, Set tier on member rows). They chose a single "Set tier" control, since setting the tier *is* approval. PRD story 17, a PRD implementation note and the Phase 2 plan text were reworded to match.
- **Sideways:**
  - The user found the navbar badge counting one too many. `createsuperuser` stored the Traveler default tier, and the count (unlike the Members page) didn't exclude superusers. I fixed it by adding a shared `pending_travelers()` query and making `create_superuser` default to the Archivist tier, with regression tests.
  - A bare `python` call failed in Git Bash (no system Python); I re-ran it through `uv run python`.
  - Choices I made that weren't in the PRD:
    - Audit-log user links use `SET_NULL`, so permanent deletes stay possible.
    - Setting an unchanged tier writes no record.
    - An Archivist can't change a superuser's tier.

## 2026-12-10 — CLAUDE.md created and Phase 1 (setup, sign-up, pending page) implemented

### Prompts
1. "Create the initial CLAUDE.md for this project. Keep it to about 20-30 lines. Include only: 1. A one-line project description. 2. The approved technology stack and package manager. 3. Durable, project-wide architecture decisions already established in the PRD. 4. Short pointers to the PRD, plan, and prototypes instead of repeating their details. Do not add commands yet ... Do not predict project structure, paths, template conventions, URL conventions, or testing commands ... Do not copy business requirements, user stories, implementation phases, rejected alternatives, or detailed feature rules ... Do not invent new architectural conventions."
2. "Confirm that this CLAUDE.md is not too detailed. Reduce it to about 20-30 lines, if necessary. Remove any feature-specific business rules and anything that predicts commands or project structure. Keep only the project description, technology stack, document pointers, and durable architecture decisions from the PRD."
3. `/implement @prd/community-wiki.md @plans\community-wiki.md Implement Phase 1.`
4. (Answered the TDD question: "Skip TDD (Recommended)".)
5. "Looks good. Add the necessary entries to CLAUDE.md."
6. (Answered the finish questions: yes, append PROMPTS.md; yes, commit and push.)

(Prompt 1 is trimmed with "..." where it repeated its own constraints.)

### Summary
- **Outcome:**
  - `CLAUDE.md` was created, then trimmed to the description, stack, PRD architecture decisions and document pointers. After Phase 1 was verified, a short Commands section was added (run server, pytest, Ruff, copy `.env.example`).
  - Phase 1 was built: a uv project, the `config` settings package, `.env` loading with python-dotenv plus `.env.example`, Ruff and pytest config, and Tailwind + DaisyUI (dark theme only) through django-tailwind-cli. It also includes the custom `accounts.User` model with tiers, email login that ignores case, a `TierRequiredMixin`, sign-up (which logs the user in), login, logout, change password, the pending page, a placeholder home page, and a navbar with the site name and themed tier.
  - 18 tests pass, Ruff check and format are clean, and the Tailwind build succeeded. The user checked the site in the browser.
- **Deviations:** none. The user accepted the recommendation to skip TDD for this setup-heavy phase.
- **Follow-up questions asked:** the user asked me to confirm the first CLAUDE.md wasn't too detailed. I removed feature rules (email login, the superuser and staff details), the `config` package line, and the detail on deletes and revisions. I kept the `accounts`/`wiki` app names as a borderline PRD decision.
- **Sideways:**
  - `uv init` added the project to the existing course-wide uv workspace (`CIDM3312/pyproject.toml`), so the virtual environment and `uv.lock` live outside this repo. I kept this because it matches the user's other projects.
  - The first `.env` was written with a byte-order mark by PowerShell and was rewritten as plain UTF-8 before use.
  - A Jinja-style `{% if self.title %}` in the base template was caught and fixed before the tests ran.
  - Some choices weren't in the PRD: python-dotenv, logging the user in right after sign-up, and the placeholder home view living in `accounts` until the wiki app exists.

## 2026-12-10 — PRD broken into a 14-phase implementation plan

### Prompts
1. "/prd-to-plan @prd\community-wiki.md"
2. "As much as I'd like fewer, I want it done right. If this makes the most logical sense, we should keep it."
3. "Did it make the most sense to have 14 phases?"
4. "Append a session log to PROMPTS.md at the repo root, under today's date, newest entry at the top (line 31); record every prompt the user gave you this session, in order, including any corrections; end the entry with a short summary: the outcome, any places where the user deviated from a recommended answer or asked follow-up questions, and anything that went sideways."

### Summary
- **Outcome:** `plans/community-wiki.md` was written. It holds 14 vertical-slice phases covering all 117 user stories, in this order:
  1. Setup and sign-up
  2. Tier management
  3. Read-only entry page
  4. Creating entries with revisions
  5. Markdown and infobox
  6. Images
  7. Editing and authors
  8. Edit conflicts
  9. Entry soft delete
  10. Browse and search
  11. Type management
  12. Account settings
  13. Account soft delete
  14. Seed command

  The plan header records the durable decisions: app-namespaced URL paths, the models and how they relate, and the tier-based permission approach.
- **Deviations:** I offered to shrink the plan by merging Phases 5 + 6 and 7 + 8. The user would have liked fewer phases but kept all 14 for correctness. They then asked whether 14 really made the most sense. I said yes, and explained why I had rejected the possible merges. I also pointed out that Phase 1 is the heaviest phase and Phase 14 is very small.
- **Sideways:**
  - I proposed the full URL list myself, because the PRD only fixed the entry URL format. The user hasn't reviewed it in detail yet.
  - I found a contradiction in the PRD: one testing bullet still says account deletion is "limited to Travelers who never posted", which conflicts with the soft-delete amendment. The plan follows the amendment. The PRD line has not been fixed yet.

## 2026-12-10 — Account deletion changed to soft delete (PRD amendment)

### Prompts
1. "I realized I may have missed something. Account deletion is meant to be soft-delete too."
2. "Well, Readers never post either. If a demotion is required, that means the admin will need to restore their tier if undoing deletions or rogue Archivist damage."
3. "Revised Option 3, and superuser-only restores."
4. "I agree. Option 1, keep both reserved."
5. "Option 2, and yes, keep their entries editable."
6. "Update PROMPTS.md."

### Summary
- **Outcome:** account deletion is now a soft delete, and `prd/community-wiki.md` was updated to match:
  - Archivists can soft-delete any non-Archivist account directly. It sets `deleted_at`/`deleted_by` and `is_active=False`, and the tier is unchanged so restoring takes one step.
  - Only the superuser restores or permanently deletes accounts, in `/admin/`. A permanent delete is still blocked while the user owns entries.
  - `TierChange` was broadened into an account audit log that records tier changes, deletions and restores.
  - A deleted account's email and username stay reserved, and the sign-up error doesn't reveal that the account was deleted.
  - Deleted members show as "(former member)" in attribution and still match username search. Their entries stay editable.

  The old account-deletion user stories (23–27) were replaced by 14 new ones, and the whole list was renumbered (117 stories). The implementation, testing and further-notes sections were updated to match.
- **Deviations:** I first recommended Option 2: Travelers only, with a demotion required before deleting a higher-tier account. The user pointed out two problems:
  - Readers never post either, so the Traveler-only line was arbitrary.
  - A required demotion doubles the cleanup, because a restore would also need a re-promotion.

  I agreed, and the recommendation changed to a revised Option 3: leave the tier alone, and fix the audit gap by broadening the log. The user accepted my recommendations for superuser-only restores, reserved email and username, the "(former member)" display, and keeping entries editable.
- **Sideways:**
  - The design from earlier in this session had made account deletion permanent (with a Traveler-and-never-posted rule) when the user meant it to be soft. The user caught this after the PRD was written, so the PRD needed an amendment rather than being right the first time.
  - My first recommendation (required demotion) had a cleanup flaw that the user spotted, not me.
  - The PRD was edited in place, and the stories were renumbered by a script. This was checked by counting the stories, not by re-reading the whole document.

## 2026-12-10 — Design interview, entry-page prototype, and PRD for Community Wiki

### Prompts
1. `/grill-me @project-idea.md`
2. "Yes, it is for a single community that shares a single fictional universe. Option 1."
3. "I don't actually have the full list. I want it to be relatively easy to add a new entry type. Would Option 2 fit that best?"
4. "Yes, Option 3. Also, I'll note this now. We want to use HTMX to minimize reloading pages, and we want to use class-based views (just my preference)."
5. "Yes, Option 1. I'll add another detail now. The search page/feature should be able to search entries by usernames; either as author or poster. So someone can search through the entries posted or authored by a specific user. I don't think we'll need a profile or userpage. We could, but it seems extra."
6. "Since we are already creating a custom user model, Option 1 probably won't be much more work, right? I agree about security and changing usernames, too."
7. "Option 1, and yes to password reset via console email."
8. "Yes, A1 and B1. We should get the names for the Posters, Authors, and Creators down. I need to figure out the logic. For example, what if a character is owned by UserA, but UserB posts the actual entry for the character that belongs to or was created by UserA. UserB would be the poster. Would UserB be on the author list? That depends if the author list is for the character or the entry. Do we need a dedicated owner/creator section on each entry? Questions like this."
9. "So, I think for clarity, the poster should probably be in the author section too. This ensure viewers can see which user posted the entry, and see that the poster was part of the group that authored the entry. Creator could be added to authors too, because that allows the author of the character to adjust or retcon things if necessary. Although, because this is meant for a close-knit community, we could leave it for the poster to add manually. Would do you think? I'll answer after this."
10. "Glossary works, Option 3, and yes, search creators too. I think keeping poster off the author list might work better for searching too. It may allow us to filter entries by whether a user was the poster or just a member of the authors."
11. "Yeah, Option 1. That is literally the point of the author list. ... No need mor a let all creator-tier users edit option. Also, we could theme the name. Unauthorized could be something like traveler or nomad. Authorized to view could be watcher or spectator. Authorized to create could be scribers. Moderators could be librarians or "keepers of knowledge"? Let's talk names next."
12. "I like Set A, but Archivist might fit better with Scribe than Keeper. Archivist implies a higher tier scribe, right? That is literally what the moderators are. ... Especially if we name it like [Name of community/universe] Archive / Great Library."
13. "A1 and B1, and keep rejected accounts as Traveler. I agree, Archivists can delete the account if necessary, because that user never made a post or has anything that prevents deletion. Also, probably best to switch internal code from CREATOR to POSTER, for consistency."
14. "Actually, Option 2 works great. It is easy to read in the code too."
15. "Option 2 sounds best. I was wondering about that myself. ... A rogue would have to promote all other Users instead, since they can't remove priviledges. This makes it easier to clean up. Do we need rollback code?"
16. "I agree about limiting account deletion. One more thing. Entries can be deleted or edited by the rogue Archivist. That is the big issue. I propose a simple version. ... How we fix it: "deleted" items are hidden and only visible in admin for confirmation. What do you think?"
17. "This is an issue... If we limit Archivists to be unable to edit entries other than their own, it seems like it would solve the issue. However, if Archivists can alter the author list (needed if the original poster account goes dormant), they can put themselves or others on and still vandalize..."
18. "Option 3, yes to the sub-question, and yes to audit log. If we store each text block of an entry seperately, we may be able to cut down on storage. Not sure if we will use HTMX for those. I guess that also depends on how we structure entry pages. We can return to it later."
19. "Option 1 with a simple formatting toolbar. I was actually really worried about this, and that solution works well. Perhaps two fields? A large one for large paragraphs and a smaller one that goes beneath the image like a pillar. We'll get entry details done, then I'll have you prototype it with the skill."
20. "Option 2 with the suggested labels add-on. We might consider putting Owner/Creator in the infobox too. Unless we scrape that and let posters just put it in the infobox. I'll probably need to see it to make sure."
21. "A1, B1 with per-type icons, and C. Not sure about 2 MB, but it is probably fine. For simplicity, we may not need images during searches. If it is easy, I guess we can keep them."
22. "Option 3 with the soft duplicate-name warning. This universe may have alternate versions of the same character, possibly created by the same creator or a different creator. ..."
23. "This is modeled after a real community who uses discord. Discord uses that plain markdown format, so I don't know if that is any issue. No backlinks for now. We might not need the toolbar if it is just to add ##. These are writers, so they probably know all this. Is there a serious reason why we needed the toolbar?"
24. "Since this is just a project, keep it as is and throw it in future work."
25. "I was thinking the same thing. These appear to be what I have used in other projects, so I agree with using them. Sure, include the line-break flag."
26. "That is my bad. I grabbed requirements from my previous project that did use APIs. If we don't need it, ignore that one."
27. "I agree, Option 2 seems best here. The chances of this happening is probably rare, so Option 2 should be enough."
28. "Yes, that should work."
29. "Yes, Option 1. A demotion might cause that user to edit or vandalize their own entries in furstration. Option 1 prevents that."
30. "Option 1, and yes, require current password for email changes."
31. "I usually put each piece in its own app, as long as there isn't constant imports. Option 2 is probably best here. I don't think I'm familiar with factory_boy, so no? What does factory_boy do?"
32. "Well, if you're going to building the tests, do we really need it?"
33. "A1 and B1."
34. "Option 1. This is just a project."
35. `/prototype the entry page layout`
36. "Option A is nearly exactly what I was looking for. Dark mode is always the best choice."
37. "Dark by default; no light mode. I should have clarified that. I imagined it slightly differently, but I like this more. That's all."
38. `/to-prd`
39. "append a session log to PROMPTS.md at the repo root, under today's date, newest entry at the top (line 31); record every prompt the user gave you this session, in order, including any corrections; end the entry with a short summary: the outcome, any places where the user deviated from a recommended answer or asked follow-up questions, and anything that went sideways."

(Prompts 11, 12, 15, 16, 22 are trimmed with "..." where they repeated reasoning; nothing that changed a decision was cut.)

### Summary
- **Outcome:** A 30-question design interview settled the whole design. Highlights:
  - One shared fictional universe, with Archivist-managed entry types.
  - A custom user model with email login and four tiers (PENDING/VIEWER/CONTRIBUTOR/MODERATOR, shown as Traveler/Reader/Scribe/Archivist).
  - A Creator / Poster / Authors glossary, with tier-gated permission helpers.
  - Soft delete, full revisions, a tier audit log and edit-conflict detection.
  - Markdown body plus a "Label: value" infobox.
  - One search view driven by the URL, with HTMX.
  - Two apps, and conftest helpers for tests.

  A three-variant entry-page prototype was built in `prototypes/entry-page.html`; variant A (Classic Wiki) was chosen, dark-only. The PRD was written to `prd/community-wiki.md`. No application code was written yet.
- **Deviations:**
  - Entry types: chose an Archivist-managed `EntryType` model over the recommended fixed choices, so new types don't need code changes.
  - Moderator tier name: changed "Keeper" (recommended Set A) to "Archivist".
  - Tier code names: first proposed renaming CREATOR to POSTER, then chose neutral names (PENDING/VIEWER/CONTRIBUTOR/MODERATOR) over the recommended themed constants.
  - Formatting toolbar: asked for one, then dropped it after asking whether it was really needed.
  - Discord-flavored Markdown: declined the recommendation and moved it to future work, but accepted the line-break flag.
  - Testing: declined factory_boy.
  - Theme: dark-only, no light toggle (the suggestion was dark default with a toggle).
- **Follow-up questions asked:**
  - Whether email login was much extra work.
  - What to do about a creator vs. poster vs. author.
  - Whether the creator should be auto-added as an author.
  - Whether rollback code was needed.
  - What factory_boy does.
  - Why a toolbar was needed.
- **Ideas the user added:**
  - Searching by username.
  - The infobox "pillar".
  - Keeping the poster separate from the authors for role filtering.
  - Soft delete as the fix for a rogue Archivist.
- **Sideways:**
  - DRF was in the requirements by mistake, carried over from a previous project. Caught at the API question and dropped; `project-idea.md` still needs updating.
  - The rogue-Archivist discussion briefly considered stopping Archivists from editing others' entries. That would have broken the spec's moderation requirement, so it was resolved with traceability (revisions, audit log) plus recoverability (soft delete) instead.
  - The prototype was opened in the browser but its rendering was never checked by the assistant. The user reviewed it visually and chose variant A.
  - The PRD added a Testing Decisions section that isn't in the template, and spelled out the redirect for outdated entry URLs.
