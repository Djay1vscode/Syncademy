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

Demo admin: `admin` / `admin123`

When adding a student, set the password on the student form. They can sign in with their student ID or email address and that password.

## Tests

```powershell
py -3.14 manage.py test
```

## Deploy to Render

The root `render.yaml` Blueprint creates the web service and its PostgreSQL database in Singapore. It uses a persistent PostgreSQL plan and an always-on web plan; current listed starting prices are approximately **US$6/month for PostgreSQL and US$7/month for the web service**, before taxes or additional usage. Review the plan and current pricing in Render before applying the Blueprint.

1. Push this project to a GitHub or GitLab repository.
2. In Render, choose **New → Blueprint**, connect the repository, and apply `render.yaml`.
3. Render installs dependencies, collects static files, applies migrations, and deploys the app. It generates `SECRET_KEY` and connects PostgreSQL through `DATABASE_URL`.
4. Create the first admin account using the service's Shell:

   ```sh
   python manage.py createsuperuser
   ```

The deployed PostgreSQL database starts empty; the local `db.sqlite3` data is not copied automatically. Do not run `seed_data` in production because it creates a demo account with a known password. The `.gitignore` excludes local environment files and the SQLite database.
