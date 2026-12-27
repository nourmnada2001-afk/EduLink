# EduLink

[Live website](https://noorabunada.pythonanywhere.com/) · [Source](https://github.com/nourmnada2001-afk/EduLink) · [Project guide](docs/Documentation.md) · [Arabic walkthrough](docs/شرح.md)

Students work through ordered lessons and can request a private session from the lesson page. Tutors manage their courses and availability. Staff approve tutors and moderate the catalogue. Prices are informational. Lessons support text and optional recording links.

## Local setup on Windows

Use Python 3.12, MySQL Server 8.4 and a running local MySQL service on 127.0.0.1:3306. In MySQL Workbench, create a local account named edulink for host 127.0.0.1 with a private password. As an administrator, run the following for a fresh installation. The second grant lets Django create and remove its disposable test database. Use a dedicated test schema with no valuable data.

```sql
CREATE DATABASE edulink CHARACTER SET utf8mb4;
GRANT ALL ON edulink.* TO 'edulink'@'127.0.0.1';
GRANT ALL ON `test\_edulink`.* TO 'edulink'@'127.0.0.1';
```

Clone the repository or extract the supplied source. Open PowerShell in the folder containing manage.py.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
python -c "import secrets; print(secrets.token_urlsafe(55))"
```

Copy the generated value into SECRET_KEY in your private .env. Set DB_PASSWORD to the local account password and retain DB_NAME=edulink, DB_USER=edulink and HOSTED=0. Keep existing .env files intact. In PyCharm select the interpreter under .venv. If activation is blocked, use .\.venv\Scripts\python.exe for each Python command.

```powershell
python manage.py shell -c "from django.db import connection; print(connection.vendor, connection.mysql_version)"
python manage.py check
python manage.py migrate
python manage.py test
python manage.py seed
python manage.py runserver
```

Confirm the vendor is mysql. Open http://127.0.0.1:8000/. Run seed once on an empty user database only. It prints random credentials to the terminal. Keep these private. Never commit a database, .env, terminal log or login file.

## Demo accounts

| Username | Start here | Try |
|---|---|---|
| student | /login/ | Enroll, mark lessons, book a future slot and review a completed booking |
| tutor | /login/ | Open Dashboard, add availability and accept requests under Bookings |
| admin | /admin/ | Select tutor profiles and run Approve selected tutors |

**Examiner access:** The hosted passwords for all three usernames are on page 1 of the private project report, under “Demo access for the examiner”. The approved teacher signs in as `tutor`. Local credentials differ from the hosted credentials. Refresh availability before demonstrating. The seed command creates seven courses with text exercises and one slot per day for seven days.

## REST API

Public reads from PowerShell, without a session:

```powershell
$base = 'https://noorabunada.pythonanywhere.com'
$courses = Invoke-RestMethod "$base/api/courses/"
$courses
Invoke-RestMethod "$base/api/courses/$($courses[0].id)/"
```

GET /api/courses/ returns published courses by approved active tutors. GET /api/courses/{id}/ adds an ordered lessons array containing id, title and order. Hidden or missing courses return 404. Lesson text and recording links require enrollment.

For booking examples, sign in as **student** in the same browser. Open /api/bookings/ for GET. An empty account returns [] with 200. To create a booking, choose a future slot from a tutor page. Inspect the booking form action /book/{slot_id}/ for its ID. In the DRF browser choose raw application/json and POST the following with the actual slot ID. This reserves a real slot. Use local demo data for practice.

```json
{"slot":1,"note":"Can we review lists?"}
```

Illustrative 201 response. GET returns an array of the student's records in this shape.

```json
{"id":12,"slot":1,"note":"Can we review lists?","status":"pending"}
```

Session POST requires CSRF. Only slot and optional note (up to 300 characters) are accepted. Duplicate, past, hidden or invalid slots return 400. Guests, tutors and staff receive 403 on bookings. Change status through the web Bookings page.

## Database

![EduLink entity relationships](docs/ERD.svg)

[Editable draw.io file](docs/EduLink.drawio). Enrollment links User to Course. Django creates the completed lessons join table. A slot can have several cancelled bookings and at most one active booking.

## PythonAnywhere

1. Use the project source and a Python 3.12 virtual environment. Install requirements.txt. For SQLite hosting only, the MySQL driver can be omitted with `python -m pip install -r <(grep -v '^mysqlclient' requirements.txt)` in Bash.
2. For a new installation create a private .env from .env.example with a fresh SECRET_KEY, HOSTED=1 and ALLOWED_HOSTS set to the assigned hostname without protocol. This selects SQLite, disables DEBUG and sets secure session and CSRF cookies. Use HTTPS.
3. Run `python manage.py migrate`, then seed only for a new empty installation. Run `python manage.py collectstatic --noinput` and `python manage.py test`.
4. Set the web app's virtual environment. Put the project directory on sys.path in the PythonAnywhere WSGI file, then import the Django application.

```python
import sys
from pathlib import Path
sys.path.insert(0, str(Path.home() / "EduLink"))
from config.wsgi import application
```

5. Reload and check the public catalogue and role-specific pages. Preserve the hosted database and environment during updates. The deployed directory was a file copy on 27 December 2026. A GitHub push alone does not update that copy.
