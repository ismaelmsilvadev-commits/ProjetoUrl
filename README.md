# Shortened URLs

A URL shortener built with Django. Users sign up, create short links with random codes, manage their own list, and anyone with a short link is redirected to the destination.

## Features

- Sign up, log in and log out (logout is POST-only, as in Django 5+)
- Create short links with a random 7-character code (letters and digits)
- "My links" page: each user sees and deletes only their own links
- Public redirect with HTTP 302; unknown codes return 404
- Only `http`, `https`, `ftp` and `ftps` URLs are accepted

## Tech stack

Python 3.13 · Django 6.1 · PostgreSQL · django-environ · Bootstrap 5 · Ruff

## Design decisions

- **302 instead of 301.** Browsers cache 301 redirects and stop hitting the server, which would break future click analytics.
- **Only the code is stored.** The full short URL is built at render time from the request, so it stays correct on any domain.
- **Collision-safe codes.** Codes come from `secrets` (not `random`, which is predictable). The `UNIQUE` constraint is the last line of defense: `Link.save()` retries on `IntegrityError`, each attempt inside `transaction.atomic()` so a failed insert doesn't abort the whole PostgreSQL transaction.
- **Ownership is enforced in the queryset, not the template.** Other users' links never leave the database, and deleting someone else's link returns 404.
- **The owner never comes from the form.** It is set from `request.user`; a forged `url_owner` field in the POST is ignored (tested).
- **Custom user model** (`AbstractUser`) from day one, so the user table can evolve without painful migrations.

## Running locally

Requirements: Python 3.13+ and PostgreSQL.

```bash
git clone https://github.com/ismaelmsilvadev-commits/ProjetoUrl.git
cd ProjetoUrl
python -m venv venv
venv\Scripts\activate          # Windows (PowerShell)
# source venv/bin/activate     # Linux / macOS
pip install -r requirements.txt
```

Create a PostgreSQL database, then copy `.env.example` to `.env` and fill in your values.
To generate a `SECRET_KEY`:

```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Then:

```bash
python manage.py migrate
python manage.py runserver
```

Open http://127.0.0.1:8000/.

## Tests and linting

```bash
python manage.py test
pip install -r requirements-dev.txt
ruff check .
ruff format --check .
```

The test suite covers authentication, link creation, ownership rules (users can't see, delete or forge ownership of others' links), code collisions (with `unittest.mock`) and the redirect.

## Roadmap

- Copy-to-clipboard button
- Deploy
- Click analytics (a table of accesses per link)
- Optional decorative alias (`/code/my-alias`)