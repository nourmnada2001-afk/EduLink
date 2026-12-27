# EduLink
Advanced Web Programming · Islamic University of Gaza · 2026–2027

Students study courses in order and book one-to-one sessions with approved tutors. A tutor can prepare drafts while waiting for approval. Administrators manage categories and approvals at /admin/. Prices are informational. No payment provider is required.

## Local setup (Windows, Python 3.12 and MySQL 8)
Run these statements as a MySQL administrator, replacing the example password with a new local password.
```sql
CREATE DATABASE edulink CHARACTER SET utf8mb4;
CREATE USER 'edulink'@'127.0.0.1' IDENTIFIED BY 'replace-this-password';
GRANT ALL ON edulink.* TO 'edulink'@'127.0.0.1';
GRANT ALL ON test_edulink.* TO 'edulink'@'127.0.0.1';
```
From the directory containing manage.py in PowerShell:
```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\python -c "import secrets; print(secrets.token_urlsafe(55))"
```
Paste the generated value into SECRET_KEY in .env. Set DB_PASSWORD to the local password. Keep HOSTED=0. Never commit .env.
```powershell
.\.venv\Scripts\python manage.py migrate
.\.venv\Scripts\python manage.py seed
.\.venv\Scripts\python manage.py test
.\.venv\Scripts\python manage.py runserver
```
Visit http://127.0.0.1:8000/. In PyCharm choose the same virtual environment.

## Demo accounts
Run seed once on a database without users. It creates **admin** (admin panel), **tutor** (approved) and **student**. Each password is random and printed once. Save these privately and send the three logins directly to the examiner. Reset a password with `python manage.py changepassword student` if needed. Seven example courses contain short text exercises. Tutors can add recording URLs. Demo slots cover the next seven days in Gaza time. Add fresh slots before presenting.

## REST API
Public GET /api/courses/ returns published courses from approved tutors. GET /api/courses/1/ includes an ordered preview (id, title, order). Full lesson text and video links require enrollment. Replace sample IDs with actual IDs.

Sign in as student and open /api/bookings/ in the browser. GET lists only your bookings. Use the browsable API's raw JSON POST form with an available slot ID (visible in the tutor page's booking form action, e.g. /book/1/).
```json
{"slot":1,"note":"Can we review lists?"}
```
Example 201 response:
```json
{"id":1,"slot":1,"note":"Can we review lists?","status":"pending"}
```
Repeat the same POST for 400. Non-students receive 403. Hidden courses return 404. Session authentication requires CSRF on POST. Basic authentication is also supported by DRF over HTTPS.

## Database
![EduLink relationships](docs/ERD.svg)

[Editable draw.io diagram](docs/EduLink.drawio). Completed lessons is Django's implicit join table. User is Django's built-in auth model. A slot can have many historical cancellations and only one active booking.

## GitHub and PythonAnywhere
1. The outer archive contains a Git bundle and a working source folder. To preserve history, run `git clone EduLink.bundle EduLink-repo` from the outer directory. Work in the clone. Update documentation and commit your own changes. Create an empty GitHub repository. Run `git remote rename origin bundle`, `git remote add origin YOUR_GITHUB_URL`, then `git push -u origin main`. Keep credentials and database files private.
2. In a PythonAnywhere Bash console clone your GitHub repository as ~/EduLink. Create a virtual environment with a supported Python 3.12 interpreter. Activate it and change to ~/EduLink. Install packages from requirements.txt. The hosted database uses SQLite, so mysqlclient can be skipped there with `grep -v '^mysqlclient' requirements.txt > /tmp/edu-requirements.txt && pip install -r /tmp/edu-requirements.txt`.
3. Copy .env.example to .env. Generate a different SECRET_KEY, set HOSTED=1 and ALLOWED_HOSTS to the exact assigned hostname without protocol. This disables debug. Run `python manage.py migrate`, `python manage.py seed` and `python manage.py collectstatic --noinput`.
4. Configure a manual Python web app with the same interpreter and virtualenv. Use the following WSGI entry, replacing USERNAME:
```python
import sys
sys.path.insert(0, '/home/USERNAME/EduLink')
from config.wsgi import application
```
5. Reload the web app. Verify the homepage, admin, student booking and REST API over HTTPS. Fill in both URLs in docs/Documentation.md, commit and push. Share demo passwords separately. Do not upload the Git bundle to the repository.
