# PRD: Community Wiki

## Problem Statement

A small, invite-only community of writers shares a single fictional universe. They currently coordinate on Discord, where lore about characters, locations, items, abilities and other parts of the world is scattered across chat history. It is hard to find, hard to keep up to date, and has no clear record of who invented something, who wrote it up, or who is allowed to change it.

The community needs one private place where verified members can read the canon of their universe. Trusted writers should be able to add and maintain entries and choose who they collaborate with, and community staff should be able to control who gets in and keep the collection in order. Nothing should be lost permanently through mistakes, misuse or simultaneous edits.

## Solution

**The [Universe] Archive** is a dark-themed Django web wiki for one shared fictional universe. The site name is a single configurable setting.

**Access.** Anyone can create an account with an email address, a public username and a password, but new accounts start as **Travelers** and see only a "pending approval" page. Community staff (**Archivists**) approve members by giving them a tier:

- **Reader:** can read everything.
- **Scribe:** can also create entries and maintain the entries they posted or were added to as an author.
- **Archivist:** can also edit or delete any entry, manage entry types, and manage member tiers.

**Entries.** Each entry has its own page in a classic wiki layout:
- Name, type badge, summary and the available actions at the top.
- A Markdown body with an auto-generated table of contents.
- A sticky sidebar with the image and an infobox. The first infobox row is the entry's in-universe Creator(s).
- A footer showing when the entry was created, when it was edited and by whom, and who authored it.

**Browsing.** Members can search, filter by type, filter by a user's role (poster, author or creator), sort and paginate. HTMX updates results live without full page reloads.

**Recovery.** Every edit is kept as a full revision, deletions of both entries and accounts are soft and reversible, tier changes and account deletions are audit-logged, and simultaneous edits are detected instead of silently overwriting each other.

**Errors.** Every failed operation shows a clear, useful message.

## User Stories

### Accounts and access

1. As a new community member, I want to create an account with my email, a public username and a password, so that I can request access to the archive.
2. As a new member, I want to sign in with my email and password, so that my public username is not part of my login credentials.
3. As a member, I want my email to be treated case-insensitively, so that "Bob@X.com" and "bob@x.com" cannot become two separate accounts.
4. As a newly registered Traveler, I want to be able to sign in and see a friendly "awaiting approval" page, so that I know my account exists and is waiting for an Archivist.
5. As a Traveler, I want every wiki page to redirect me to the pending page, so that I cannot see any content before I am verified.
6. As a Traveler, I want to still be able to log out and change my password while waiting, so that I am not stuck with an unusable account.
7. As a member, I want to sign out, so that nobody else can use my session on a shared computer.
8. As a member who forgot my password, I want to request a password-reset link by email, so that I can regain access without staff help.
9. As a member, I want an account settings page where I can change my public username, so that I can update how I am credited.
10. As a member, I want to change my email address, so that I can keep my login current.
11. As a member, I want changing my email to require my current password, so that someone using my unattended session cannot take over my account.
12. As a member, I want to change my password, so that I can keep my account secure.
13. As a member, I want a clear error when the username or email I choose is already taken, so that I know to pick another.
14. As a member, I want my username changes to show up everywhere I am credited, so that attribution stays correct after a rename.

### Tiers and moderation

15. As an Archivist, I want to see a list of pending Travelers, so that I can verify new sign-ups.
16. As an Archivist, I want a count badge in the navigation showing how many Travelers are waiting, so that I notice new sign-ups without checking manually.
17. As an Archivist, I want to approve a Traveler by setting their tier to Reader or Scribe from the user list, so that approving is fast and does not reload the page.
18. As an Archivist, I want to leave a rejected account as a Traveler, so that it stays locked out without needing a separate "banned" state.
19. As an Archivist, I want to set any member's tier (Traveler, Reader, Scribe or Archivist) as long as they are not an Archivist, so that I can manage access as the community changes.
20. As an Archivist, I want to be able to promote a trusted member to Archivist, so that moderation duties can be shared.
21. As the site owner (superuser), I want to be the only one who can demote an Archivist, so that moderators cannot remove each other in a dispute.
22. As any user, I want to be prevented from changing my own tier, so that nobody can escalate or accidentally remove their own access.
23. As an Archivist, I want to delete any non-Archivist account (Traveler, Reader or Scribe) directly, so that spam sign-ups and departed or removed members can be cleared out without demoting them first.
24. As the site owner, I want account deletion in the app to be a soft delete that deactivates the account (it can no longer sign in) but keeps its record and tier, so that any deletion can be undone in one step.
25. As the site owner, I want Archivists to be unable to delete Archivist accounts or their own account, so that moderators cannot remove each other.
26. As the site owner, I want to be the only one who can restore a deleted account, from the admin site, so that a rogue Archivist cannot undo or hide their own actions.
27. As the site owner, I want to see deleted accounts in the admin site and either restore them or permanently delete them, so that I have the final say on removal.
28. As the site owner, I want the database to refuse to permanently delete any user who still owns entries, so that entries are never orphaned or deleted along with an account.
29. As the site owner, I want a deleted account's email and username to stay reserved until it is permanently deleted, so that a removed member cannot simply sign up again and nobody can take over a former member's name in old attribution.
30. As a person signing up with an email that belongs to an existing (possibly deleted) account, I want a message that the email is in use and that I should contact an Archivist if it is mine, so that I know what to do without the site revealing another member's status.
31. As the site owner, I want every tier change, account deletion and account restore recorded with who did it, who it applied to, when, and (for tier changes) the old and new tier, so that I can trace and manually undo any misuse from one log.
32. As the site owner, I want to view that account audit log in the admin site, so that I can investigate problems.
33. As a Reader, I want deleted members to still appear as posters, authors and creators, marked "(former member)", so that credit stays accurate and I know they are no longer active.
34. As a Reader, I want username search to still find entries by deleted members, so that their work remains discoverable.
35. As an author or Archivist, I want entries posted by a deleted member to remain editable under the usual rules, so that their work keeps being maintained.
36. As a poster, I want deleted members to be excluded from the author and creator pickers, so that I don't add inactive accounts.
37. As the site owner, I want my superuser account to count as an Archivist in the app, so that I can never lock myself out of moderation.
38. As a member, I want to see my tier shown with its themed name (Traveler, Reader, Scribe, Archivist), so that the site feels like part of our universe.

### Entry types

39. As an Archivist, I want a "Manage entry types" page in the app, so that I can add new types (such as Faction or Event) without a developer.
40. As an Archivist, I want to rename entry types, so that the categories can evolve with the universe.
41. As an Archivist, I want to be blocked, with a clear message, from deleting an entry type that is still in use, so that no entries are left without a type.
42. As an Archivist, I want to set suggested infobox labels for each type (for example Character → Species, Age, Affiliation), so that new entries start with a consistent infobox.
43. As an Archivist, I want to upload a default icon for each type, so that entries without an image still look good.
44. As the site owner, I want Character, Location, Item and Ability to exist automatically on a fresh database, so that the wiki works immediately after setup.
45. As the site owner, I want to manage entry types from the Django admin as a backup, so that I can fix anything the custom page cannot.

### Creating and editing entries

46. As a Scribe, I want to create an entry with a name, type, summary, Markdown body, infobox, optional image and creator(s), so that I can document part of our universe.
47. As a Scribe, I want to automatically be recorded as the entry's poster, so that it is always clear who put the entry on the wiki.
48. As a Scribe, I want the infobox field pre-filled with the suggested labels for the chosen type, so that I know which facts to fill in.
49. As a Scribe, I want to write the infobox as simple "Label: value" lines, so that it is fast to type and still renders as a neat table.
50. As a Scribe, I want lines in the infobox without a label to appear as full-width notes, so that I can add short remarks.
51. As a Scribe, I want to credit the entry's in-universe creator(s) by picking member accounts, so that credit is accurate and survives username changes.
52. As a Scribe, I want to credit creators who are not members (or "the community") in a free-text field, so that collective or outside creations can be credited.
53. As a Scribe, I want to be required to give at least one creator (linked or free-text), so that every entry has attribution.
54. As a Scribe, I want to write the body in Markdown that I already know from Discord, so that I don't need to learn a new editor.
55. As a Scribe, I want single line breaks in my text to be kept, so that my Discord-style short lines are not merged into one paragraph.
56. As a Scribe, I want a "Formatting help" note under the body field that explains how this Markdown differs from Discord, so that I am not surprised by the result.
57. As a Scribe, I want any HTML or scripts I paste to be sanitized, so that entries cannot break the page or attack readers.
58. As a Scribe, I want to upload one optional image (JPG, PNG, WebP or GIF, up to 2 MB), so that my entry has a picture.
59. As a Scribe, I want a clear error when my image is too large or not a real image, so that I can fix it.
60. As a Scribe, I want to be allowed to give my entry the same name as an existing entry, so that alternate versions and variants of characters can exist.
61. As a Scribe, I want a soft warning when another entry already has the same name (showing its type and poster), so that I can add a distinguishing parenthetical if I want.
62. As a Scribe, I want to link to other entries with ordinary Markdown links, so that I can cross-reference lore.
63. As a reader or writer, I want a "Copy link" button on every entry, so that I can quickly paste a link to it.
64. As a poster, I want to add and remove authors on my entry, so that I choose who helped write it and who may keep editing it.
65. As a poster, I want the author picker to offer only Scribes and above, so that I cannot add people who could never edit.
66. As a poster, I want to search for authors as I type, so that adding them is quick.
67. As an author, I want to edit an entry I was added to, so that I can help maintain it, including retconning a character I created.
68. As an author, I want to be unable to delete the entry or change the authors list, so that those decisions stay with the poster.
69. As a poster, I want to edit and delete my own entries, so that I keep control of my work.
70. As an Archivist, I want to edit any entry and manage any entry's authors, so that I can fix problems and rescue entries whose poster has gone inactive.
71. As an Archivist, I want to delete any entry, so that I can remove content that does not belong.
72. As a Scribe who is not the poster, I want to be unable to delete entries I don't own, so that only posters and Archivists can remove content.
73. As a writer, I want my save to be refused (with my text kept in the form) if someone else saved the entry while I was editing, so that neither of us loses work without knowing.
74. As a writer facing an edit conflict, I want a message explaining who saved and how to merge, so that I can resolve it.
75. As a demoted member, I want my name to remain as poster or author on entries I worked on, so that attribution history stays accurate.
76. As the community, we want a member who has been demoted below Scribe to lose the ability to edit or delete their entries, so that a demotion actually takes away power.
77. As a re-promoted member, I want my previous editing rights to return automatically, so that a temporary demotion is easy to reverse.

### Viewing entries

78. As a Reader, I want each entry to have its own page with a readable, stable URL, so that I can bookmark and share it.
79. As a Reader, I want entry URLs to keep working after an entry is renamed, so that links in other entries and in Discord don't break.
80. As a Reader, I want old URLs with an outdated name to redirect to the current one, so that the address stays tidy.
81. As a Reader, I want to see breadcrumbs, the entry name, its type badge and its summary at the top of the page, so that I know where I am and what the entry is.
82. As a Reader, I want a table of contents built from the body's section headings, so that I can jump around long entries.
83. As a Reader, I want the image and infobox in a sidebar that stays visible while I scroll, so that key facts are always in view.
84. As a Reader, I want the infobox to show the entry's creator(s) first, so that I know whose idea this is.
85. As a Reader, I want entries without an image to show their type's default icon, so that pages and cards still look complete.
86. As a Reader, I want the bottom of each entry to show the date it was created, so that I know how old it is.
87. As a Reader, I want the bottom of each entry to list when it was edited and by whom (most recent first, with older edits collapsed), so that I can see how actively it is maintained.
88. As a Reader, I want the bottom of each entry to list the authors with the poster shown first and labelled, so that I know who wrote it.
89. As a member, I want to see only the action buttons I am allowed to use, so that the page is not cluttered with things I can't do.
90. As a Reader, I want deleted entries to disappear from pages and search, so that I only see current canon.

### Browsing and search

91. As a Reader, I want to browse all entries in a paginated list (20 per page), so that I can explore the archive.
92. As a Reader, I want to search entries by text across name, summary, infobox and body, so that I can find lore even when I don't know the name.
93. As a Reader, I want entries whose name matches my search to appear first, so that the most relevant results are at the top.
94. As a Reader, I want to filter entries by type, so that I can see only characters, only locations, and so on.
95. As a Reader, I want to search for entries connected to a username, so that I can see everything a particular member is involved in.
96. As a Reader, I want to narrow a username search by role (any, poster, author or creator), so that I can tell what someone posted apart from what they helped write or invented.
97. As a Reader, I want to sort entries by date created or date last edited, newest or oldest first, so that I can find new or recently updated lore.
98. As a Reader, I want results to update as I type or change filters without a full page reload, so that browsing feels fast.
99. As a Reader, I want the browser address to update with my current search and filters, so that I can bookmark or share a search and use the back button.
100. As a Reader, I want result cards to show each entry's image (or type icon), name, type and summary, so that I can scan results quickly.
101. As a Reader, I want card images to load only when they scroll into view, so that result pages load quickly.

### Recovery and safety

102. As the site owner, I want every save of an entry to store a full revision (content, authors list, editor and time), so that any edit, including vandalism, can be traced and undone.
103. As the site owner, I want to view and restore any past revision of an entry in the admin site, so that I can recover from mistakes or misuse.
104. As the site owner, I want old image files kept when an image is replaced, so that restoring a revision also restores its image.
105. As the site owner, I want deleting an entry in the app to hide it rather than erase it, recording who deleted it and when, so that deletions can be reversed.
106. As the site owner, I want to see deleted entries in the admin site and either restore them or permanently delete them, so that I have the final say on removal.
107. As the site owner, I want permanently deleting an entry to also clean up its stored image files, so that storage does not fill with orphaned files.

### Errors and feedback

108. As a member, I want form errors shown next to the field that caused them, plus a summary at the top of the form, so that I can quickly fix my input.
109. As a member, I want confirmation messages (such as "Entry saved" or "UserA approved as Reader") shown as toasts, so that I know my action worked.
110. As a member, I want those messages to appear after actions that don't reload the page, too, so that feedback is consistent everywhere.
111. As a member, I want a clear message if a live action fails because of a server or network problem, so that I am never left wondering why nothing happened.
112. As a member who opens a page I'm not allowed to see or use, I want a themed "access denied" page explaining which tier is required and what to do, so that I know how to proceed.
113. As a member who follows a broken or deleted link, I want a themed "not found" page with a way back to browsing, so that I'm not stranded.
114. As a member, I want a friendly error page if something goes wrong on the server, so that the site never shows a raw crash screen.

### Development and demonstration

115. As the developer, I want a command that fills a development database with one demo account per tier and about 15 sample entries (including name variants, authors, creators, infoboxes and revisions), so that I can test and present every feature quickly.
116. As the developer, I want that demo command to refuse to run when debug mode is off, so that demo accounts with known passwords never reach a real deployment.
117. As the developer, I want secrets and debug mode read from an untracked environment file, with a documented example file in the repository, so that no secrets are committed.

## Implementation Decisions

### Stack and project organization
- The stack is Python, Django, SQLite, uv, Ruff, Tailwind CSS with DaisyUI via django-tailwind-cli, HTMX, and pytest with pytest-django.
- Django REST Framework is not used.
- All views are class-based.
- There are two Django apps, split by domain:
  - **accounts:** the custom user model, tiers, account soft delete, the account audit log, sign-up, login and logout, password reset, account settings, the pending page, Archivist user management, the tier-checking view mixin, and the shared permission helper functions.
  - **wiki:** entry types, entries, revisions, the entry list and search view, entry create/edit/delete, author management, entry-type management, and Markdown and infobox rendering.
- Project settings live in a config package named `config`, not a doubled project-name folder.
- Shared templates (base layout, navbar, toasts, error pages) live in a project-level templates directory.
- The UI is DaisyUI's dark theme only. There is no light mode and no theme toggle.
- The site name comes from one setting and is used throughout the templates.

### User model and tiers
- A custom user model extends Django's abstract user and is configured before the first migration.
- Email is unique, required, lowercased on save, and used as the login field.
- Username is unique, public and changeable, and is still collected when creating a superuser.
- The tier is an integer-choices field on the user. The code names describe what each tier does; the display labels are themed:

  | Code name | Value | Label |
  |---|---|---|
  | PENDING | 0 | Traveler |
  | VIEWER | 1 | Reader |
  | CONTRIBUTOR | 2 | Scribe |
  | MODERATOR | 3 | Archivist |

- Tier checks are "at least" comparisons. New accounts default to PENDING.
- Superusers are treated as MODERATOR in the app.
- The tier is the only source of permissions in the app. Django's staff and superuser flags only control access to the admin site.
- A tier-required view mixin enforces the minimum tier on each view. Travelers are redirected to the pending page; other users who lack the tier get a 403.
- The user also has a soft-delete timestamp and a soft-delete user. Soft-deleting an account sets both and also sets Django's built-in active flag to false, so the standard authentication backend refuses to log the account in. The tier is left unchanged, so restoring the account brings it back exactly as it was. Inactive accounts fail every permission check whatever their tier.
- Soft-deleted accounts stay in the database, so the existing unique constraints keep their email and username reserved. Only a permanent delete frees them.

### Permission rules
- Permission rules live in shared helper functions: can view, can edit an entry, can delete an entry, can manage an entry's authors, can change a user's tier, and can delete a user. Views and templates both use them.
- **Viewing:** Reader and above.
- **Editing:** Archivists can edit any entry. Otherwise the user must be Scribe or above *and* be the poster or one of the authors.
- **Deleting and managing authors:** Archivists can do it on any entry. Otherwise the user must be Scribe or above *and* be the poster.
- **Changing tiers:**
  - Nobody can change their own tier.
  - Archivists can set any tier on non-Archivist users, including promoting them to Archivist.
  - Only a superuser can change an Archivist's tier.
- **Deleting accounts:**
  - All account deletion in the app is a soft delete.
  - Archivists can soft-delete any non-Archivist account directly, at any tier, whether or not it has posted. No demotion is needed first.
  - Nobody can delete their own account, and only a superuser can delete an Archivist account.
  - Only the superuser can restore or permanently delete accounts, in the admin site. A permanent delete is refused while the user is still the poster of any entry, counting soft-deleted entries.

### Account audit log
- Each record stores an action (tier changed, deleted or restored), the target user, the user who did it, and a timestamp. Tier changes also store the old and new tier.
- One record is written for every tier change, account deletion and account restore, whether it happened in the app or in an admin-site restore action.
- The log is read-only in the admin site and can be filtered by actor, target and action. There is no automatic rollback.

### Sign-up, login and account pages
- Login, logout, password-change and password-reset use Django's built-in authentication views. During development, email goes to the console.
- Sign-up is a custom create view using a user-creation form with email, username and password.
- If the email or username is already taken, including by a soft-deleted account, the error says it is in use. For an email, it also tells the person to contact an Archivist if the account is theirs. It never says whether the existing account was deleted.
- The account settings page lets users update their username and email; changing the email requires the current password. Password changes use the built-in view.
- Users cannot delete their own accounts.
- The pending page is reachable by Travelers, who can also reach logout and password management. Every other wiki page redirects Travelers to it.

### Archivist user management
- One page shows pending Travelers and all members with their tiers.
- Tier changes, including approving a Traveler, happen through one "Set tier" control per row, submitted with HTMX. It updates the affected row in place and shows a toast.
- The navbar shows Archivists a count of pending Travelers.
- Rejected users simply stay at the Traveler tier.
- Archivists have a Delete action, with a confirmation step, on every non-Archivist row except their own. It soft-deletes the account, writes an audit record, and removes the row.
- Soft-deleted accounts are left out of the user list, the pending-Traveler count, and the author and creator pickers.

### Displaying deleted members
- One reusable template snippet renders a user's name everywhere a user is shown: the attribution footer, the infobox creator row, the edit history and search results. For inactive accounts it adds a muted "(former member)" marker.
- Username search still matches deleted members' entries in every role.
- Entries whose poster or authors have been deleted are unchanged and stay editable under the normal rules. A deleted poster or author cannot edit, because they cannot log in.

### Entry types
- The entry-type model has:
  - a name
  - a URL-safe slug that is generated once and stays fixed when the type is renamed
  - suggested infobox labels
  - an optional default icon image
- Entries reference their type with a protected foreign key, so a type with entries cannot be deleted. The user sees a useful message instead.
- A data migration seeds Character, Location, Item and Ability.
- Archivists manage types on an in-app page (list, add, rename, edit labels and icon, delete). The type model is also registered in the admin site.

### Entry model
- Fields:
  - name (not unique)
  - entry type
  - short plain-text summary
  - Markdown body
  - infobox text
  - optional image
  - linked creators (many-to-many to users, optional)
  - free-text "other creators" (optional)
  - poster (foreign key to user, protected, set automatically at creation, never changed)
  - authors (many-to-many to users, holding only the extra editors, never the poster)
  - created timestamp
  - last-updated timestamp
  - soft-delete timestamp and soft-delete user
- Validation requires at least one linked creator or a non-empty free-text creator.
- The default model manager excludes soft-deleted entries. A second manager includes them, for the admin site and for ownership checks.
- The last-updated timestamp is set on every saved revision and is what "sort by date edited" uses.
- When a user saves an entry whose name matches an existing entry, they get a soft, non-blocking warning naming the other entry's type and poster.

### Images
- An entry can have one image. It is optional, validated as a real image with Pillow, limited to JPG, PNG, WebP and GIF, and capped by a size setting that defaults to 2 MB.
- Images are stored under media during development and served locally.
- Replaced image files are kept so that revisions can reference them. Files are removed only when the superuser permanently deletes an entry or deletes revisions, and only once no remaining revision or entry references them.
- When an entry has no image, the page and its cards show the type's default icon, or a generic placeholder if the type has none.

### Revisions
- Every create and every edit stores a revision record with:
  - the entry
  - the editor
  - a timestamp
  - a revision number
  - a full copy of the content: name, type, summary, body, infobox, image reference, linked creators, free-text creators, and the authors list
- The entry page's "edited" list comes from these revision records.
- The admin site lets the superuser view revisions and restore one, which writes a new revision. Old revision content is not shown to regular users.
- The superuser can also delete a revision in the admin site, as a failsafe for data that must be removed. Deleting revisions also removes any image file that no other revision or entry still references, so a bad image can be removed by deleting every revision that uses it. The app itself only ever adds revisions.

### Edit conflicts
- The edit form carries the revision number the user started from in a hidden field.
- On save, if the entry's current revision number is higher, the save is refused. The form is re-displayed with the user's text intact and a message saying who saved in the meantime and how to merge.

### Soft delete
- Deleting an entry in the app (by its poster or an Archivist) only sets the soft-delete timestamp and user, after a confirmation step.
- In the admin site the superuser can filter deleted entries and use actions to restore them or permanently delete them.
- Only entries that were already soft-deleted can be permanently deleted, so a permanent delete always takes two steps: delete in the app first, then remove for good in the admin. Live entries have no Delete button in the admin, and the bulk permanent-delete action skips them with a warning.

### Markdown and infobox rendering
- The body is rendered with a CommonMark Markdown library with single line breaks kept, then sanitized with nh3.
- Section headings get anchor IDs, and the page builds a table of contents from them.
- There is no formatting toolbar. A collapsible formatting-help note explains the syntax and how it differs from Discord.
- The infobox is parsed line by line:
  - Lines containing "Label: value" become two-column table rows, and values are rendered as inline Markdown so links work.
  - Lines without a label become full-width notes.
- The creator row is drawn from the creator fields and always comes first.
- Entry links are ordinary Markdown links to the entry's ID-based URL.

### URLs and entry page layout
- Entry URLs combine the ID and a slug of the name. The ID alone identifies the entry; a request with an outdated slug is redirected to the current one.
- The entry page follows the chosen prototype layout ("Classic Wiki", variant A):
  - Breadcrumbs.
  - A header with the name, type badge and summary, plus action buttons on the right: Edit, Manage authors, Copy link, Delete. Buttons only appear when the matching permission helper allows them.
  - A two-column body: on the left, a contents box and the Markdown body; on the right, a sticky sidebar with the image (or type icon), the name, and the infobox table with the creator row first.
  - A full-width attribution footer in three columns: Created; Edited (three most recent, newest first, with "Show N more"); Authors (poster first with a "poster" badge, then the other authors).
- "Copy link" copies the entry's canonical URL to the clipboard and confirms with a toast.

### Author management
- The poster or an Archivist manages authors through an HTMX search-as-you-type picker that offers only users at Scribe tier or above.
- Authors who were demoted later stay listed but get no edit rights.
- Every change to the authors list is captured in the next revision.

### Browse and search
- A single list view reads everything from the query string:
  - text query
  - entry type
  - username and role (any, poster, author or creator)
  - sort (created or edited, ascending or descending)
  - page
- Text search uses case-insensitive "contains" lookups across name, summary, infobox and body. Results whose name matches are ordered ahead of other matches.
- Username search matches the poster, the authors or the linked creators, depending on the role filter.
- Results are paginated at 20 per page.
- When the request comes from HTMX, the view returns only the results partial. HTMX triggers on typing (with a short delay) and on filter changes, and pushes the URL into browser history.
- Result cards show a lazily loaded image or type icon, plus the name, type badge and summary.

### Errors and messages
- Form errors appear inline with a summary alert at the top of the form.
- Success and info messages use Django's messages framework and display as DaisyUI toasts.
- A small middleware appends pending messages to HTMX responses as an out-of-band swap into the toast container.
- A small script listens for HTMX response-error and send-error events and shows an error toast.
- Custom themed 403, 404 and 500 templates explain the problem and what to do next. The 403 page names the required tier.

### Seed data
- A management command (seed demo) creates:
  - one demo user per tier with known passwords
  - about 15 sample entries across the types, including same-name variants, authors, linked and free-text creators, infoboxes, Markdown bodies and several revisions each
- It refuses to run when DEBUG is off.

### Configuration
- `SECRET_KEY` and `DEBUG` are read from an untracked environment file, and an example file documents them.
- Email uses Django's console backend.
- The project runs locally only, using the django-tailwind-cli runserver command.

## Testing Decisions

- A good test checks behavior a user or another module can observe: who may do what, what an HTTP response contains or redirects to, what ends up in the database. It does not check private implementation details, so tests should survive refactoring.
- Tests use pytest with pytest-django, and each app keeps its tests in its own tests folder.
- Test data comes from plain helper functions (make user, make entry, make entry type) in a shared conftest, not factory_boy, so the tests read as ordinary Python.
- Modules to test, roughly by priority:
  - **Permission helpers:** exhaustive coverage of every tier crossed with poster, author and unrelated user, for view, edit, delete, manage authors, tier changes and account deletion, including inactive (deleted) users, demoted posters and authors, Archivist-on-Archivist changes, self-changes and superuser behavior.
  - **Views, through the test client:** Travelers redirected to the pending page; 403s for too-low tiers; sign-up creates a Traveler; login by email; email changes need the current password; username and email uniqueness errors (including emails and usernames reserved by soft-deleted accounts); the Archivist delete action soft-deletes non-Archivists of any tier and returns 403 when the target is an Archivist or the Archivist themselves; soft-deleted accounts cannot log in.
  - **Account soft delete:**
    - Archivists can delete non-Archivists at any tier, but not Archivists or themselves.
    - A deleted account cannot log in and keeps its tier.
    - Its email and username stay reserved, and the sign-up error doesn't reveal that it was deleted.
    - Deleted accounts are left out of the user list, pending count and pickers, but still show with "(former member)" in attribution and still match username search.
    - Entries of a deleted poster stay editable by their authors.
    - The admin restore brings the account back with its tier unchanged.
    - A permanent delete is refused while the user owns entries.
  - **Account audit log:** one correct record per tier change, deletion and restore, and none when an action is refused.
  - **Entry lifecycle:**
    - Creating an entry sets the poster and writes revision 1.
    - Editing writes a new revision with a full content copy, including the authors list.
    - A stale revision number triggers the conflict refusal and keeps the user's text.
    - Soft delete hides the entry from the list, detail pages and search.
    - The admin restore and permanent-delete actions work.
    - Deleting a type or user that is still in use is blocked.
  - **Validation:** the at-least-one-creator rule; image type and size limits; the duplicate-name warning that doesn't block saving.
  - **Markdown rendering:** input text produces the expected sanitized HTML, including kept line breaks, stripped scripts and heading anchors.
  - **Infobox parsing:** label/value rows, notes, inline links and edge cases such as blank lines and colons inside values.
  - **Search and list view:** text matching across fields with name matches first, the type filter, username plus each role filter, sort orders, pagination, and HTMX requests returning the partial template.
  - **HTMX message middleware:** messages are appended to HTMX responses as an out-of-band swap.
  - **URL behavior:** outdated slugs redirect to the canonical URL; IDs of deleted entries return 404.
- There is no prior art in this codebase yet. These tests set the convention for later work.

## Out of Scope

- A REST API (DRF), including a read-only API for a Discord bot.
- Deployment and production setup: hosting, static file serving for production, real SMTP email, and production security settings.
- Discord-flavored Markdown extensions (underline with double underscores, spoiler tags, subtext).
- A formatting toolbar or rich-text editor.
- Backlinks ("Linked from" lists).
- Wiki-style double-bracket links and a link-insertion picker.
- Generated image thumbnails, image galleries, or more than one image per entry.
- Per-section editing of entry bodies.
- Structured infobox data and searching by individual infobox fact.
- Showing or comparing old revisions to non-superusers, and automatic rollback of tier changes.
- An "open editing" option that lets all Scribes edit an entry.
- User profile pages.
- Self-service account deletion.
- Email verification at sign-up (staff approval is the gate) and social login.
- A banned tier or state, beyond leaving rejected users as Travelers.
- Multiple worlds or universes.
- A light theme or theme toggle.
- Full-text search engines (such as SQLite FTS5), stemming and relevance ranking beyond name-first ordering.
- Edit locks.

## Further Notes

- **Glossary used throughout:**
  - **Creator:** who invented the in-universe subject. Attribution only, with no permissions.
  - **Poster:** the account that created the wiki entry. Exactly one per entry, set once.
  - **Authors:** additional accounts the poster lets edit the entry.

  Posters often add a character's creator as an author as a courtesy, but this is never automatic.
- **Threat model:** Archivists are trusted. The design does not try to stop a rogue Archivist; it makes every action traceable (revisions, the account audit log) and reversible (soft delete of entries and accounts, revision restore). Only the superuser can demote or delete Archivists and restore deleted entries and accounts, and permanent deletion of anything is superuser-only.
- **Prototype:** the entry page layout was chosen from a three-variant UI prototype kept in the prototypes folder, variant A ("Classic Wiki"). The chosen direction is recorded at the top of that file.
- **Future work** (recorded during design): Discord-flavored Markdown, backlinks, generated thumbnails, galleries, per-section editing, a read-only API, and deployment.
- **Project requirements document:** the original requirements document still lists Django REST Framework. It should be updated to match the decision to drop it.
- **Universe name:** not chosen yet. The site name setting holds a placeholder until it is.
