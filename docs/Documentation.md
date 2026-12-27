# EduLink — An Integrated Educational Platform
Islamic University of Gaza · Faculty of Information Technology  
Advanced Web Programming (Django) · 2026–2027  
Instructor: Eng. Alaa Emad Al-Hout  
Student: Mohammed Mahmoud Abu Nada  
University ID: 220232273  
Website: [Add the live PythonAnywhere URL after deployment]  
Source: https://github.com/nourmnada2001-afk/EduLink

## 1. Purpose
EduLink connects self-paced learning with private tutoring. A student can finish a lesson independently or open the instructor’s calendar directly from the lesson. Course prices and hourly rates help students compare options.

## 2. Accounts and administration
Registration creates a Django user and a linked student or tutor profile. Tutors enter their specialization and rate. An administrator selects profiles and runs Approve selected tutors. Until then, the tutor’s profile, courses and slots remain hidden from learners. Administrators manage categories and inspect courses, reviews and bookings. The navigation changes with the role. A custom decorator checks access and individual queries check ownership. Middleware updates last_activity.

## 3. Courses
Visitors search titles, choose categories and page through six results at a time. Students can save courses in their current session. Enrollment is unique per student and course. Lessons have a unique order within a course, text and an optional recording link. The server checks prior lessons before allowing access. Progress is 100 times the number of distinct completed lessons divided by the current lesson count, or zero for an empty course. Tutors manage their own courses and lessons from the dashboard.

## 4. Scheduling
Times use Asia/Gaza. The end must follow the start. For one tutor on one date, two intervals overlap when the existing start precedes the new end and the existing end follows the new start. Adjacent slots are valid. Slots with booking history are locked against edits. The booking service checks tutor approval, start time and occupancy inside a transaction. A unique slot and active flag pair prevents double booking. Cancellation clears the flag to NULL, preserving history.

| Current | Next | Actor and condition |
|---|---|---|
| Pending | Confirmed | Tutor |
| Pending | Cancelled | Student or tutor |
| Confirmed | Cancelled | Student or tutor before start |
| Confirmed | Done | Tutor at or after the end |

Other changes are rejected. A student can review their own completed booking once, with a score of 1–5. The dashboard uses Avg for ratings and displays booking and course counts.

## 5. Implementation and verification
The accounts, courses, tutoring and api applications share Django ORM models. Function-based views render inherited templates with CSRF-protected forms. DRF provides two public course endpoints and a student booking endpoint. MySQL is configured for development. The PythonAnywhere configuration uses SQLite and disables debug. See README for setup, API examples and demo account generation.

The automated suite checks role and ownership restrictions, tutor visibility, progress, slot validation, booking transitions, cancellation, reviews and REST responses. All ten tests passed locally with MySQL and separately with the SQLite hosting configuration. Live hosting still requires verification.

![Entity relationships](ERD.svg)
