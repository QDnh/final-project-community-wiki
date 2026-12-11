# Plan: Community Wiki

> Source PRD: [prd/community-wiki.md](../prd/community-wiki.md)

## Architectural decisions

Durable decisions that apply across all phases:

- **Stack**: Python, Django, SQLite, uv, Ruff, Tailwind CSS + DaisyUI (dark theme only) via django-tailwind-cli, HTMX, pytest + pytest-django. No Django REST Framework. All views are class-based.
- **Project layout**: settings in a `config` package; two apps, `accounts` and `wiki`; shared templates (base layout, navbar, toasts, error pages) in a project-level `templates/` directory; each app keeps tests in its own `tests/` folder with plain helper functions (make user, make entry, make entry type) in a shared conftest.
- **Configuration**: `SECRET_KEY` and `DEBUG` from an untracked `.env`, documented by a committed example file. Site name is one setting used by every template. Image size limit is a setting (default 2 MB). Email uses the console backend.
- **URLs** (app-namespaced):
  - `accounts:` under `/accounts/`: `signup/`, `login/`, `logout/`, `password_change/`, `password_reset/` (and Django's reset confirm/done pages), `pending/`, `settings/`, `users/` (Archivist user management), `users/<pk>/tier/`, `users/<pk>/delete/`.
  - `wiki:` at the root: `/` (browse and search), `entries/new/`, `entries/<pk>/<slug>/` (canonical entry page; `entries/<pk>/` and outdated slugs redirect to it), `entries/<pk>/edit/`, `entries/<pk>/delete/`, `entries/<pk>/authors/` (plus an HTMX author-search endpoint beneath it), `types/`, `types/new/`, `types/<type-slug>/edit/`, `types/<type-slug>/delete/`.
  - Entries are identified by primary key; the name slug is cosmetic. Entry types are identified by a slug that is fixed at creation.
- **Models**:
  - `accounts.User`: custom user model extending Django's abstract user, set up before the first migration. Unique lowercased email is the login field; unique, changeable public username; integer `tier` (PENDING 0 Traveler, VIEWER 1 Reader, CONTRIBUTOR 2 Scribe, MODERATOR 3 Archivist), defaulting to PENDING; soft-delete timestamp and soft-delete user (soft delete also clears `is_active`).
  - `accounts` audit log: action (tier changed / deleted / restored), target user, actor, timestamp, old and new tier for tier changes. Read-only in admin.
  - `wiki.EntryType`: name, fixed slug, suggested infobox labels, optional default icon. Seeded by a data migration with Character, Location, Item, Ability.
  - `wiki.Entry`: name (not unique), type (protected FK), summary, Markdown body, infobox text, optional image, linked creators (M2M to User), free-text other creators, poster (protected FK to User, set once), authors (M2M to User, never includes the poster), created and last-updated timestamps, soft-delete timestamp and user. Default manager hides soft-deleted entries; a second manager includes them.
  - `wiki` Revision: entry, editor, timestamp, revision number, and a full copy of the content (name, type, summary, body, infobox, image reference, linked creators, free-text creators, authors list).
- **Authorization**: the tier is the only source of permissions in the app (superusers count as MODERATOR; `is_staff` and `is_superuser` only control admin access). A tier-required view mixin redirects Travelers to the pending page and returns 403 to other users below the required tier. Shared permission helper functions (can view, edit entry, delete entry, manage authors, change tier, delete user) are used by both views and templates. Inactive users fail every check.
- **Feedback**: Django messages shown as DaisyUI toasts; a middleware appends pending messages to HTMX responses as an out-of-band swap; a small script shows an error toast on HTMX response or send errors.

---

## Phase 1: Project setup, sign-up and the pending page

**User stories**: 1, 2, 3, 4, 5, 6, 7, 37, 38, 117

### What to build

Set up the uv project, the `config` settings package, `.env` loading, Ruff, pytest, and Tailwind/DaisyUI with the dark base layout and site-name navbar. Create the `accounts` app with the custom User model and tiers before the first migration. A visitor can sign up with email, username and password; the new account is a Traveler. They can log in by email (case-insensitive), see a themed "awaiting approval" page, change their password and log out, while any other wiki URL redirects them to the pending page. A placeholder home page exists behind the tier-required mixin so the redirect can be demonstrated. The user's tier appears with its themed label in the navbar.

### Acceptance criteria

- [ ] `uv run` and the django-tailwind-cli runserver command start the site with the dark theme and the configured site name.
- [ ] `SECRET_KEY` and `DEBUG` come from `.env`; an example file is committed and `.env` is git-ignored.
- [ ] Sign-up creates a PENDING user with a lowercased email; "Bob@X.com" and "bob@x.com" cannot both register.
- [ ] Login works with email + password, not username; `createsuperuser` still asks for a username.
- [ ] A Traveler visiting the home page is redirected to the pending page; logout and password change still work for them.
- [ ] A superuser is treated as an Archivist by the tier check.
- [ ] Tests cover sign-up, login by email, email case-insensitivity, and the Traveler redirect.

---

## Phase 2: Archivist approval and tier management

**User stories**: 15, 16, 17, 18, 19, 20, 21, 22, 31, 32, 109, 110, 111

### What to build

Add the "can change tier" permission helper and an Archivist-only user management page listing pending Travelers and all members with their tiers. A single "Set tier" control per row (submitted with HTMX) approves Travelers and sets any allowed tier; it updates the row in place and shows a toast. The navbar shows Archivists a count of pending Travelers. Every tier change writes an audit record, which the superuser can browse (read-only, filterable) in the admin. Build the toast system, the HTMX message middleware, and the HTMX error-toast script here, since this is the first live action.

### Acceptance criteria

- [ ] Nobody can change their own tier; Archivists can set any tier on non-Archivists (including promotion to Archivist); only a superuser can change an Archivist's tier.
- [ ] Setting a Traveler's tier updates the row without a page reload and shows a "UserA approved as Reader" toast.
- [ ] The navbar badge shows the number of pending Travelers to Archivists only.
- [ ] Each successful tier change writes exactly one audit record with actor, target, time, and old and new tier; refused changes write none.
- [ ] The audit log is read-only in the admin and filterable by actor, target and action.
- [ ] Messages are appended to HTMX responses as an out-of-band swap; a failed HTMX request shows an error toast.
- [ ] Permission-helper tests cover every tier against every target tier, self-changes and superuser behavior.

---

## Phase 3: Entry types and the read-only entry page

**User stories**: 44, 45, 63, 78, 79, 80, 81, 112, 113, 114

### What to build

Create the `wiki` app with the EntryType and Entry models (no revisions yet), seed the four starting types in a data migration, and register both in the admin so entries can be created there for now. Readers and above can open an entry at its ID-plus-slug URL and see the Classic Wiki layout skeleton: breadcrumbs, name, type badge and summary, the body as plain text, the sidebar with the infobox as plain text, and a Copy link button that copies the canonical URL and shows a toast. Add themed 403 (naming the required tier), 404 and 500 pages.

### Acceptance criteria

- [ ] A fresh database contains Character, Location, Item and Ability.
- [ ] Entry types and entries can be managed in the admin.
- [ ] `entries/<pk>/` and `entries/<pk>/<old-slug>/` redirect to the canonical `entries/<pk>/<current-slug>/`; renaming an entry keeps old links working.
- [ ] Readers can view entries; Travelers are redirected to the pending page.
- [ ] The 403 page names the required tier; the 404 page links back to browsing; the 500 page is themed (verified with DEBUG off).
- [ ] Copy link copies the canonical URL and confirms with a toast.
- [ ] Tests cover the slug redirects, a 404 for unknown IDs, and access by tier.

---

## Phase 4: Creating entries, with revisions

**User stories**: 46, 47, 51, 52, 53, 86, 102, 108

### What to build

Add the Revision model. Scribes and above can create an entry in the app with name, type, summary, body, infobox, linked creators (picked from member accounts) and free-text creators. The poster is set automatically and never shown as editable. Saving writes Revision 1 with a full content copy and sets the last-updated timestamp. The form shows field errors inline plus a summary alert at the top. The entry page footer shows the created date.

### Acceptance criteria

- [ ] Readers get a 403 on the create page; Scribes and Archivists can create.
- [ ] A new entry has the current user as poster and exactly one revision (number 1) containing a full content copy.
- [ ] Saving with no linked creator and no free-text creator is refused with an inline error and a top-of-form summary.
- [ ] A successful save redirects to the entry page with an "Entry saved" toast.
- [ ] The footer shows the created date.
- [ ] Tests cover the poster, revision 1 contents and the at-least-one-creator rule.

---

## Phase 5: Markdown body, infobox and table of contents

**User stories**: 48, 49, 50, 54, 55, 56, 57, 62, 82, 83, 84

### What to build

Render the body with a CommonMark library with single line breaks kept, then sanitize it with nh3. Give headings anchor IDs and build a contents box from them. Parse the infobox line by line: "Label: value" lines become table rows with inline Markdown values, and other lines become full-width notes. The creator row, built from the creator fields, always comes first. The sidebar is sticky. On the create form, choosing a type pre-fills the infobox with that type's suggested labels, and a collapsible formatting-help note explains how this Markdown differs from Discord.

### Acceptance criteria

- [ ] Single line breaks in the body are kept; `<script>` and unsafe HTML are stripped.
- [ ] Headings have anchor IDs and appear in the contents box as links.
- [ ] Infobox rows render as label/value pairs; values support inline links; unlabeled lines are full-width notes; colons inside values and blank lines are handled.
- [ ] The creator row appears first and lists linked and free-text creators.
- [ ] Choosing a type on the create form pre-fills its suggested labels when the infobox is empty.
- [ ] Markdown links to other entries' URLs work.
- [ ] Unit tests cover Markdown rendering and infobox parsing, including edge cases.

---

## Phase 6: Images

**User stories**: 43 (icon display only), 58, 59, 85, 104

### What to build

Entries accept one optional image, validated with Pillow as a real JPG, PNG, WebP or GIF under the size setting. Images are stored under media and served locally in development. Each revision records its image reference, and replaced files are kept. Entries without an image show their type's default icon, or a generic placeholder if the type has none.

### Acceptance criteria

- [ ] Valid images up to 2 MB upload and display in the sidebar.
- [ ] Oversized files and files that are not real images are refused with a clear field error.
- [ ] Replacing an image keeps the old file on disk, and the older revision still references it.
- [ ] Entries without an image show the type icon or the generic placeholder.
- [ ] Tests cover the type and size limits.

---

## Phase 7: Editing and author management

**User stories**: 64, 65, 66, 67, 68, 69, 70, 75, 76, 77, 87, 88, 89

### What to build

Add the edit, delete and manage-authors permission helpers. The poster, authors and Archivists can edit an entry; each save writes a new full revision. The poster and Archivists can manage authors through an HTMX search-as-you-type picker offering only Scribes and above; author changes are captured in the next revision. The footer gains the "Edited" column (three most recent, newest first, "Show N more") built from revisions, and the "Authors" column (poster first with a "poster" badge). The entry header shows only the action buttons the user is allowed to use.

### Acceptance criteria

- [ ] Edit rights: Archivists on any entry; otherwise Scribe-or-above *and* poster or author. Delete and author management: Archivists, or a Scribe-or-above poster.
- [ ] A poster or author demoted below Scribe loses edit rights but stays credited; re-promotion restores them.
- [ ] The author picker searches as you type and never offers Travelers, Readers or the poster.
- [ ] Every edit writes a new revision including the current authors list.
- [ ] The footer shows edit history and authors as specified.
- [ ] Buttons a user can't use are not rendered, and the matching URLs return 403.
- [ ] Permission-helper tests cover every tier against poster, author and unrelated user, including demoted users.

---

## Phase 8: Edit conflicts and the duplicate-name warning

**User stories**: 60, 61, 73, 74

### What to build

The edit form carries the revision number it started from in a hidden field. If the entry has a newer revision when the form is saved, the save is refused, the form is shown again with the user's text intact, and a message says who saved in the meantime and how to merge. On create and edit, when another entry already has the same name, the user sees a soft, non-blocking warning naming that entry's type and poster.

### Acceptance criteria

- [ ] A save based on a stale revision number is refused; no revision is written and the submitted text is preserved.
- [ ] The conflict message names the user who saved the newer revision.
- [ ] Same-name entries can be saved; a warning names the other entry's type and poster.
- [ ] Tests cover the conflict refusal and the non-blocking warning.

---

## Phase 9: Entry soft delete and admin recovery

**User stories**: 71, 72, 90, 103, 105, 106, 107

### What to build

The poster or an Archivist can delete an entry after a confirmation step. Deleting only sets the soft-delete timestamp and user, and the entry disappears from pages and lists. In the admin, the superuser can filter deleted entries and restore them or delete them permanently, which also removes their stored image files. The admin also lists an entry's revisions and can restore one, which writes a new revision. Deleting revisions in the admin also removes image files that nothing else references any more.

### Acceptance criteria

- [ ] Only the poster (Scribe or above) or an Archivist can delete; others get a 403.
- [ ] A deleted entry's URL returns 404 and the entry no longer appears in lists.
- [ ] Admin actions restore deleted entries and permanently delete them, removing their image files.
- [ ] Restoring a revision in the admin writes a new revision with that content, including its image and authors.
- [ ] The superuser can delete a single revision in the admin (failsafe for data that must be removed).
- [ ] Deleting revisions (one at a time or in bulk) removes each image file that no other revision or entry still references; a file still in use is kept.
- [ ] Tests cover soft delete visibility, the admin actions and revision restore.

---

## Phase 10: Browse and search

**User stories**: 91, 92, 93, 94, 95, 96, 97, 98, 99, 100, 101

### What to build

The root URL becomes a single list view driven entirely by the query string: text query, entry type, username and role (any, poster, author, creator), sort (created or edited, ascending or descending), and page. Text search uses case-insensitive "contains" across name, summary, infobox and body, with name matches first. Results are paginated at 20 per page. HTMX refreshes the results partial on typing (with a short delay) and on filter changes, and pushes the URL into history. Cards show a lazily loaded image or type icon, name, type badge and summary.

### Acceptance criteria

- [ ] Text search matches all four fields, and name matches are ordered first.
- [ ] Type, username + role, and sort filters work alone and combined.
- [ ] Pagination shows 20 per page and keeps the active filters.
- [ ] HTMX requests return only the results partial; full requests return the whole page; the address bar reflects the current search.
- [ ] Card images use lazy loading.
- [ ] Tests cover each filter, ordering, pagination and the HTMX partial.

---

## Phase 11: In-app entry type management

**User stories**: 39, 40, 41, 42, 43

### What to build

An Archivist-only page lists entry types and lets Archivists add, rename, edit suggested labels and upload a default icon, and delete types. Renaming keeps the slug fixed. Deleting a type that still has entries (including soft-deleted ones) is blocked with a clear message.

### Acceptance criteria

- [ ] Only Archivists can reach the type pages.
- [ ] New types appear in the create form and the type filter.
- [ ] Renaming a type keeps its slug and existing URLs.
- [ ] Deleting a type in use is refused with a message; an unused type can be deleted.
- [ ] Tests cover access, the fixed slug and the protected delete.

---

## Phase 12: Account settings and password reset

**User stories**: 8, 9, 10, 11, 12, 13, 14

### What to build

A settings page lets any signed-in member change their username and email; changing the email requires the current password. Password change and password reset use Django's built-in views, with reset emails printed to the console. Uniqueness errors are clear. Because attribution uses user relationships, renames show up everywhere automatically.

### Acceptance criteria

- [ ] Username changes take effect immediately across attribution.
- [ ] Email changes without the correct current password are refused.
- [ ] Taken usernames and emails produce clear field errors.
- [ ] Password reset sends a working link to the console.
- [ ] Tests cover the password requirement and the uniqueness errors.

---

## Phase 13: Account soft delete and former members

**User stories**: 23, 24, 25, 26, 27, 28, 29, 30, 33, 34, 35, 36

### What to build

Add the "can delete user" helper and a Delete action, with confirmation, on every non-Archivist row of the user management page except the user's own. It soft-deletes the account (deactivating it, keeping its tier), writes an audit record and removes the row. In the admin, the superuser can see deleted accounts and restore them (with an audit record) or permanently delete them; the database refuses to permanently delete a user who is still the poster of any entry, including soft-deleted ones. Deleted accounts keep their email and username reserved, and sign-up shows the "in use, contact an Archivist" message without revealing deletion. A shared snippet renders every user name and marks inactive users "(former member)". Deleted accounts are left out of the user list, pending count and pickers, but still match username search.

### Acceptance criteria

- [ ] Archivists can delete Travelers, Readers and Scribes; nobody can delete themselves; only a superuser can delete an Archivist.
- [ ] A deleted account cannot log in and keeps its tier; admin restore brings it back unchanged.
- [ ] Each delete and restore writes one audit record; refused attempts write none.
- [ ] Permanent deletion of a user who still posts entries is refused.
- [ ] Signing up with a deleted account's email or username fails with the standard "in use" message.
- [ ] Deleted members appear as "(former member)" in the footer, the infobox creator row, the edit history and search results, and still match username search.
- [ ] Deleted members are left out of the user list, pending count, and author and creator pickers.
- [ ] Entries posted by a deleted member remain editable by their authors and by Archivists.
- [ ] Tests cover all of the above.

---

## Phase 14: Demo seed command

**User stories**: 115, 116

### What to build

A `seed_demo` management command fills a development database with one demo account per tier (known passwords) and about 15 sample entries across the types: same-name variants, authors, linked and free-text creators, infoboxes, Markdown bodies, and several revisions each. It refuses to run when DEBUG is off.

### Acceptance criteria

- [ ] Running the command on an empty dev database produces the demo users and entries, and every feature can be demonstrated with them.
- [ ] Running it with DEBUG off exits with an error and changes nothing.
- [ ] Tests cover the DEBUG guard and the created data.
