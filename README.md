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

The root `render.yaml` Blueprint creates only a Render web service in Singapore. It uses SQLite on the service's ephemeral filesystem, so no separate database service is created. Review current web-service pricing in Render before applying the Blueprint.

1. Push this project to a GitHub or GitLab repository.
2. In Render, choose **New → Blueprint**, connect the repository, and apply `render.yaml`.
3. Render installs dependencies, collects static files, applies migrations, and deploys the app. It generates `SECRET_KEY` and enables SQLite.
4. Create the first admin account using the service's Shell:

   ```sh
   python manage.py createsuperuser
   ```

Sign in using the username or email and password you entered. If the account exists but you need to reset its password, run `python manage.py changepassword <username>` in the service Shell.

This web-service-only setup is for demos and testing, not real school data: SQLite files on Render's ephemeral filesystem may be lost during a deploy, restart, or instance replacement, including student records and accounts. Local `db.sqlite3` data is not copied to Render. Do not run `seed_data` on a public service because it creates a demo account with a known password. For persistent production data, use a persistent database. The `.gitignore` excludes local environment files and the SQLite database.
