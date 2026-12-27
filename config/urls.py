from django.contrib import admin
from django.urls import path
from accounts import views as a
from courses import views as c
from tutoring import views as t
from api import views as api

urlpatterns = [
    path("admin/", admin.site.urls),
    path("register/", a.register, name="register"),
    path("login/", a.signin, name="login"),
    path("logout/", a.signout, name="logout"),
    path("profile/", a.profile, name="profile"),
    path("", c.courses, name="courses"),
    path("library/", c.library, name="library"),
    path("courses/<int:pk>/", c.detail, name="detail"),
    path("courses/<int:pk>/save/", c.favorite, name="favorite"),
    path("courses/<int:pk>/enroll/", c.enroll, name="enroll"),
    path("lessons/<int:pk>/", c.study, name="study"),
    path("dashboard/", t.dashboard, name="dashboard"),
    path("create/", c.manage, name="create"),
    path("edit/<int:course_id>/", c.manage, name="edit"),
    path("remove/<int:course_id>/", c.manage, {"remove": True}, name="remove"),
    path(
        "edit/<int:course_id>/new/", c.manage, {"lesson_mode": True}, name="new_lesson"
    ),
    path(
        "edit/<int:course_id>/<int:lesson_id>/",
        c.manage,
        {"lesson_mode": True},
        name="edit_lesson",
    ),
    path(
        "remove/<int:course_id>/<int:lesson_id>/",
        c.manage,
        {"lesson_mode": True, "remove": True},
        name="remove_lesson",
    ),
    path("tutors/", t.tutors, name="tutors"),
    path("tutors/<int:pk>/", t.tutors, name="person"),
    path("slots/new/", t.slot, name="slot"),
    path("slots/<int:pk>/", t.slot, name="edit_slot"),
    path("book/<int:pk>/", t.book, name="book"),
    path("bookings/", t.bookings, name="bookings"),
    path("bookings/<int:pk>/", t.change, name="change"),
    path("review/<int:pk>/", t.review, name="review"),
    path("api/courses/", api.courses, name="api_courses"),
    path("api/courses/<int:pk>/", api.detail, name="api_detail"),
    path("api/bookings/", api.bookings, name="api_bookings"),
]
