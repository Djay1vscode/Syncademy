# Syncademy

Django 5 school schedule management dashboard.

## Run

```powershell
py -3.14 -m pip install -r requirements.txt
py -3.14 manage.py migrate
py -3.14 manage.py seed_data
py -3.14 manage.py runserver
```

Open http://127.0.0.1:8000/login/

Local demo admin (after running `seed_data`): `admin` / `admin123`. This account is not created on Render.

When adding a student, set the password on the student form. They can sign in with their student ID or email address and that password.

## Tests

```powershell
py -3.14 manage.py test
```

## Deploy to Render

The root `render.yaml` Blueprint creates one Render web service in Singapore with a 1 GB persistent disk mounted at `/var/data`. SQLite stores the database at `/var/data/db.sqlite3`, so account data survives service restarts and deploys without a separate database service. Review current web-service and disk pricing in Render before applying the Blueprint.

1. Push this project to a GitHub or GitLab repository.
2. In Render, choose **New → Blueprint**, connect the repository, and apply `render.yaml`.
3. Before deploying, set `DJANGO_SUPERUSER_PASSWORD` as a secret in the service's Environment settings. Optionally set `DJANGO_SUPERUSER_USERNAME` (defaults to `admin`) and `DJANGO_SUPERUSER_EMAIL`. To change an existing admin password without the Shell, set `DJANGO_SUPERUSER_RESET_PASSWORD`; it takes precedence over the initial password variable.
4. Render installs dependencies and collects static files during the build. At startup, it applies migrations after the disk is mounted, creates the initial superuser if it does not exist, then starts the app. It generates `SECRET_KEY`.
5. After the successful deploy, remove whichever password variable you set from the service environment. The initial-password variable creates an account only if missing; the reset variable updates the configured superuser. Both passwords must pass Django's validators.

Only files stored under `/var/data` persist on the disk. This disk-backed SQLite setup is limited to one service instance and does not support zero-downtime deploys; for larger production workloads, use managed PostgreSQL. Existing local or ephemeral production database contents are not copied automatically, so back up any existing production data before switching. Do not run `seed_data` on a public service because it creates a demo account with a known password. The `.gitignore` excludes local environment files and the local SQLite database.
