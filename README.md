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
3. Render installs dependencies and collects static files during the build. At startup, it applies database migrations after the persistent disk is mounted, then starts the app. It generates `SECRET_KEY`.
4. Create the first admin account using the service's Shell:

   ```sh
   python manage.py createsuperuser
   ```

Sign in using the username or email and password you entered. If the account exists but you need to reset its password, run `python manage.py changepassword <username>` in the service Shell.

Only files stored under `/var/data` persist on the disk. This disk-backed SQLite setup is limited to one service instance and does not support zero-downtime deploys; for larger production workloads, use managed PostgreSQL. Existing local or ephemeral production database contents are not copied automatically, so back up any existing production data before switching. Create the production admin in the service Shell after the first deploy. Do not run `seed_data` on a public service because it creates a demo account with a known password. The `.gitignore` excludes local environment files and the local SQLite database.
