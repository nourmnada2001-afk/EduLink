# EduLink — An Integrated Educational Platform

Islamic University of Gaza · Faculty of Information Technology  
Advanced Web Programming (Django) · 2026–2027 · Eng. Alaa Emad Al-Hout

[Website](https://noorabunada.pythonanywhere.com/) · [GitHub](https://github.com/nourmnada2001-afk/EduLink) · [Setup and API examples](../README.md)

## From a lesson to a session

A visitor can search published courses and inspect approved tutors. A student enrolls in a course, follows its ordered lessons and marks each completed lesson. The lesson page also links to its tutor's calendar. A student selects a future time and submits a note. The tutor sees the request in Bookings and confirms or declines it. After the session ends, the tutor marks it done and the student can leave one review.

## Architecture

- **accounts** handles registration, sign-in, POST sign-out and profile updates. Tutor accounts start unapproved. A staff action approves selected tutor profiles. The Activity middleware records last_activity for authenticated profiles.
- **courses** provides title search, category filtering and pages of six results. Students store favorites in the session. Tutors create, edit and delete their own courses and lessons. A lesson may have text and an optional recording URL.
- **tutoring** manages Gaza-local availability, bookings and reviews. The dashboard shows courses, the booking count and Avg over ratings. The rating_stars filter formats the result.
- **api** exposes DRF serializers and function-based endpoints. Course detail returns a lesson outline. The web lesson view checks enrollment and prior completion before returning full content.

Django resolves named routes in config/urls.py. Function views render templates extending base.html with role-specific navigation and messages. Forms include CSRF tokens. The static stylesheet uses a flexible grid and a narrow-screen media query. Staff manage categories and inspect courses, bookings and reviews in the admin panel.

## Data model

![Entity relationships](ERD.svg)

[Editable diagram](EduLink.drawio). User is the Django authentication record. Profile is optional for staff. Enrollment is the explicit join between students and courses. Django generates a second join for completed lessons. Reviews link to a booking, so the student and tutor follow from that booking.

## Rules and checks

| Rule | Enforcement | Example automated test |
|---|---|---|
| BR-1 | published(), tutors() and reserve() require approved active tutors | test_hidden_tutor |
| BR-2 | get_or_create and unique student/course pair | test_enrollment |
| BR-3 | 100 × completed in course / total, rounded to two decimals. Empty courses return 0 | test_enrollment |
| BR-4 | Start must be in the future and end must follow start | test_slot_validation |
| BR-5 | Same tutor and date conflict if old start < new end and old end > new start. Adjacent slots are valid | test_slot_validation |
| BR-6 | Atomic reservation, slot lock on MySQL and unique (slot, active). Cancellation sets active to NULL for reuse | test_cancel, test_late |
| BR-7 | Booking.change reloads the booking inside a transaction and rejects all unlisted moves | test_lifecycle, test_session_boundaries_and_ownership |
| BR-8 | Only the owner of a done booking can rate it once, from 1 to 5 | test_lifecycle |
| BR-9 | login_required, role_required and StudentOnly check identity and role | test_nonstudent_access |
| BR-10 | Course, lesson, availability and booking queries restrict records to the owner | test_lesson_ownership, test_api |

| From | To | Who and when |
|---|---|---|
| pending | confirmed | Assigned tutor |
| pending | cancelled | Student owner or assigned tutor |
| confirmed | cancelled | Either participant before the start |
| confirmed | done | Assigned tutor at or after the end |

A slot with booking history cannot be edited. Done and cancelled are terminal states. A cancelled slot can receive another request only while its start remains in the future.

## Verification on 27 December 2026

- Hosted baseline from main at 3c60dab. Application and template fingerprints matched. The settings file matched after adding secure session and CSRF cookies. HOSTED=1 selects SQLite with DEBUG disabled. The existing ten tests passed in the hosting virtual environment on an isolated test database.
- Without session cookies the live homepage, course list API and course 1 API returned 200. The booking API returned 403. The bookings web page redirected to login. The three demo accounts were active and the tutor was approved.
- The review version adds the same cookie settings, fixes empty search results and expands the test suite to 20. All 20 passed using the SQLite hosting configuration, both in a separate workspace and in an isolated copy of f023adb in the PythonAnywhere virtual environment. Migration checks found no pending model changes. The review version requires separate deployment.
- A previous run recorded ten passing tests on MySQL 8.4.13. The expanded suite still needs a MySQL run. The review environment lacked a server and the client development libraries. See README for the local setup.
- The API creation tests used isolated data. The live catalogue contained seven courses and no recording URLs. Check the mobile layout, live student booking flow and future availability before the demonstration. No simultaneous booking load test was performed.
