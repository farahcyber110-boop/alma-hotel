# How to run ALMA Hotel Amman

A local demo: it runs on your own computer and has no online link. These steps are for Windows (PowerShell).

## 1. Install once

[Git](https://git-scm.com/), [Python 3.14](https://www.python.org/), [Node.js 24](https://nodejs.org/), [PostgreSQL 17](https://www.postgresql.org/) and GNU gettext (`winget install --id mlocati.GetText --exact`). Then open a new terminal.

## 2. Get the project

```powershell
git clone https://github.com/farahcyber110-boop/alma-hotel.git
cd alma-hotel
```

## 3. Create the database

Run this and enter the PostgreSQL password chosen during installation:

```powershell
& "C:\Program Files\PostgreSQL\17\bin\psql.exe" -h localhost -U postgres
```

Then type these lines, choosing your own password (letters and digits), and finish with `\q`:

```sql
CREATE ROLE alma LOGIN CREATEDB PASSWORD 'yourpassword';
CREATE DATABASE alma OWNER alma ENCODING 'UTF8' TEMPLATE template0;
```

## 4. Settings

```powershell
Copy-Item .env.example .env
notepad .env
```

Change these three lines and save:

```
DJANGO_SECRET_KEY=any-long-random-text-of-50-characters-or-more
DJANGO_DEBUG=True
DATABASE_URL=postgres://alma:yourpassword@localhost:5432/alma
```

## 5. Prepare (first time only)

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.lock
npm ci
npm run build
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_demo
.\.venv\Scripts\python.exe manage.py compilemessages -l ar --ignore=.venv
.\.venv\Scripts\python.exe manage.py createsuperuser
```

The last command creates your administrator account.

## 6. Run

```powershell
.\.venv\Scripts\python.exe manage.py runserver
```

- Website: http://127.0.0.1:8000
- Staff admin: http://127.0.0.1:8000/admin/

Stop with `Ctrl+C`. Next time, only step 6 is needed.

## Try it

Choose dates on the home page → pick a room → create an account → check out → **Pay at Hotel** → download the confirmation PDF → see it under **My Stays** and in the admin.
