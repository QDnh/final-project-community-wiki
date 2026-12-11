# Community Wiki

A private, invite-only Django wiki where a community of writers documents one shared fictional universe.

## Stack

- Python, Django, SQLite, HTMX, Tailwind CSS + DaisyUI (via django-tailwind-cli)
- Package manager: **uv**. Linting/formatting: Ruff. Tests: pytest + pytest-django.
- Not used: Django REST Framework.

## Commands

- Run the site (Django + Tailwind watcher): `uv run python manage.py tailwind runserver`
- Apply migrations: `uv run python manage.py migrate`
- Tests: `uv run pytest`. The full suite takes several minutes, so while working run only the affected files (`uv run pytest path/to/test_file.py`), and run the full suite once, at the end of a phase or before committing.
- Lint and format: `uv run ruff check .` and `uv run ruff format .`
- Demo data (dev only, needs `DEBUG=True`): `uv run python manage.py seed_demo`. It refuses to run twice; `uv run python manage.py flush` clears the database first (and removes the superuser).
- Copy `.env.example` to `.env` before first run.
- `python` is not on PATH; use `uv run python`.

## Architecture decisions (from the PRD)

- All views are class-based.
- Two Django apps split by domain: `accounts` and `wiki`.
- A custom user model, set up before the first migration.
- The user's tier is the only source of app permissions, checked through shared helper functions used by both views and templates.
- Deletes are soft and reversible; entry edits are kept as revisions.
- DaisyUI dark theme only. The site name comes from a single setting.
- Secrets and `DEBUG` come from an untracked environment file, never committed.

## Conventions

- Permission helpers live in `accounts/permissions.py`; templates use them through the `permissions` tag library (`{% load permissions %}`).
- Views require a minimum tier through `TierRequiredMixin` (`accounts/mixins.py`) and its `required_tier`; it sends Travelers to the pending page and raises a 403 whose message names the needed tier.
- `Entry.objects` hides soft-deleted entries; use `Entry.all_objects` only in the admin and for ownership checks. Soft-delete and undo through `Entry.soft_delete(user)` and `Entry.restore()`.
- Every entry save or author change (app or admin) calls `Entry.save_revision(editor)` after the creators and authors are saved, in the same transaction; it is the only place revisions are written.
- Actions that change accounts go through `accounts/services.py`, which checks permission and writes the audit record.
- A deleted account has `deleted_at` set and `is_active=False`, and keeps its tier. Member lists, counts and pickers filter `is_active=True`; attribution and username search include deleted accounts.
- Show a member's name with `{% include "user_name.html" with person=... %}`, which marks deleted (inactive) accounts "(former member)"; never print `.username` directly in attribution.
- Feedback uses Django `messages`; `HtmxMessagesMiddleware` turns them into toasts on HTMX responses too, so views never build toasts themselves.
- User-written Markdown (entry bodies, infobox values) is rendered only through `wiki/rendering.py`, which sanitizes with nh3; templates use `|safe` only on its output.
- Forms show errors inline under each field plus a summary alert from `templates/form_errors.html` at the top.
- Generic views whose model is `User` set `context_object_name` (e.g. `"account"`); the default `user` hides the signed-in user from the navbar and permission tags.
- Auth URLs are namespaced `accounts:`; built-in auth views get explicit `success_url`s, and Django's auth templates are overridden in `templates/registration/` so they use namespaced URL names.
- HTMX views check the `HX-Request` header and return a partial template; views that push URLs (`hx-push-url`) return the full page for `HX-History-Restore-Request` and add `Vary: HX-Request`. HTMX is a pinned local copy in `assets/js/`, not a CDN.
- The browse and search page (`wiki.views.EntryListView`) is the site root, URL name `home`; "Browse" links and redirects after deleting use it.
- Image fields use `UploadedImageField` (`wiki/images.py`), which accepts only real JPG, PNG, WebP and GIF files up to `MAX_IMAGE_SIZE`. Replaced or cleared image files are never deleted, because revisions reference them; files are removed only by the superuser's permanent deletes, through `delete_unused_image_files` (`wiki/models.py`). It runs after the database change is committed and keeps any file an entry or revision still uses.
- A custom admin action that replaces Django's bulk delete must be registered under the name `delete_selected` (copy the action with `dataclasses.replace`, as `EntryAdmin.get_actions` does): Django's confirmation page always posts that name back. Admin action tests should submit the action name the confirmation page actually contains.
- Tests build data with the plain helpers in the root `conftest.py` (`make_user`, `make_entry_type`, `make_entry`, `make_image`), not factory libraries. Uploads go to a temporary `MEDIA_ROOT` in every test.

## References

- Requirements, user stories and detailed rules: [prd/community-wiki.md](prd/community-wiki.md)
- Phased implementation plan: [plans/community-wiki.md](plans/community-wiki.md)
- Chosen entry page layout (variant A, "Classic Wiki"): [prototypes/entry-page.html](prototypes/entry-page.html)

## Maintaining this file

- Only edit this file when the user asks. If something seems worth adding, suggest it instead.
- Add only durable, project-wide facts: verified commands, established conventions, and architecture decisions. Keep the file under ~70 lines.
- Feature rules, phase details, and one-off fixes belong in the PRD, plan, tests, or code, not here.
