# Community Wiki

A private, invite-only Django wiki where a community of writers documents one shared fictional universe.

## Stack

- Python, Django, SQLite, HTMX, Tailwind CSS + DaisyUI (via django-tailwind-cli)
- Package manager: **uv**. Linting/formatting: Ruff. Tests: pytest + pytest-django.
- Not used: Django REST Framework.

## Commands

- Run the site (Django + Tailwind watcher): `uv run python manage.py tailwind runserver`
- Tests: `uv run pytest`
- Lint and format: `uv run ruff check .` and `uv run ruff format .`
- Copy `.env.example` to `.env` before first run.

## Architecture decisions (from the PRD)

- All views are class-based.
- Two Django apps split by domain: `accounts` and `wiki`.
- A custom user model, set up before the first migration.
- The user's tier is the only source of app permissions, checked through shared helper functions used by both views and templates.
- Deletes are soft and reversible; entry edits are kept as revisions.
- DaisyUI dark theme only. The site name comes from a single setting.
- Secrets and `DEBUG` come from an untracked environment file, never committed.

## References

- Requirements, user stories and detailed rules: [prd/community-wiki.md](prd/community-wiki.md)
- Phased implementation plan: [plans/community-wiki.md](plans/community-wiki.md)
- Chosen entry page layout (variant A, "Classic Wiki"): [prototypes/entry-page.html](prototypes/entry-page.html)

## Maintaining this file

- Only edit this file when the user asks. If something seems worth adding, suggest it instead.
- Add only durable, project-wide facts: verified commands, established conventions, and architecture decisions. Keep the file under ~70 lines.
- Feature rules, phase details, and one-off fixes belong in the PRD, plan, tests, or code, not here.
