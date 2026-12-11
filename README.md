# final-project-community-wiki

A private, invite-only Django wiki where a community of writers documents one shared fictional universe.

## Running locally

1. Copy `.env.example` to `.env` and fill in `SECRET_KEY`.
2. Apply migrations: `uv run python manage.py migrate`
3. Start the site (Django + Tailwind watcher): `uv run python manage.py tailwind runserver`

## Demo data

With `DEBUG=True`, fill an empty database with demo accounts and about 15 sample entries:

```
uv run python manage.py seed_demo
```

Every demo account uses the password `demo-password-123`. Sign in with the email:

| Tier | Username | Email |
|---|---|---|
| Traveler | wanderer | traveler@example.com |
| Reader | lorekeeper | reader@example.com |
| Scribe | inkwell | scribe@example.com |
| Scribe | quillfeather | scribe2@example.com |
| Archivist | archivist | archivist@example.com |
| Scribe (deleted) | oldhand | former@example.com |

`oldhand` is a deleted account, shown as "(former member)" on the entries they worked on. One
entry is soft-deleted, for trying the admin restore. The admin site needs a superuser, which the
command does not create: run `uv run python manage.py createsuperuser`. The command refuses to run
with `DEBUG` off, or if the demo accounts already exist (`uv run python manage.py flush` clears the
database to start over).

Tests: `uv run pytest`. Lint and format: `uv run ruff check .` and `uv run ruff format .`

## Viewing the themed error pages (403, 404, 500)

The 403 page shows with any settings. The themed 404 and 500 pages only appear when `DEBUG` is off;
with `DEBUG=True`, Django shows its own debug pages instead.

With `DEBUG` off, the development server also stops serving static files, so the pages would load
without their CSS. To see them styled:

1. In `.env`, set `DEBUG=False`.
2. Start the server with `--insecure`, which serves static files even with `DEBUG` off:
   `uv run python manage.py tailwind runserver --insecure`
3. Visit any unknown URL, such as `/entries/9999/x/`, to see the 404 page.
4. When you are done, set `DEBUG=True` again and restart without `--insecure`.

`--insecure` is for local testing only; this project is not set up for deployment.
