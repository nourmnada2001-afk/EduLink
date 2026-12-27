import secrets
from datetime import timedelta, time
from unittest.mock import patch
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from accounts.models import Profile
from courses.models import Course, Lesson, Enrollment, Category
from .models import AvailabilitySlot, Booking, Review, local_now


class PlatformTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.t = User.objects.create_user("teacher")
        cls.s = User.objects.create_user("learner")
        cls.other = User.objects.create_user("other")
        for u in (cls.s, cls.other, cls.t):
            Profile.objects.create(
                user=u,
                role="tutor" if u == cls.t else "student",
                is_approved=u == cls.t,
            )
        cls.c = Course.objects.create(
            tutor=cls.t,
            title="Python",
            level="Beginner",
            category=Category.objects.create(name="Web"),
            price=0,
            is_published=True,
        )
        cls.one, cls.two = [
            Lesson.objects.create(
                course=cls.c, title=str(i), order=i, content="Exercise"
            )
            for i in (1, 2)
        ]
        cls.slot = AvailabilitySlot.objects.create(
            tutor=cls.t,
            date=local_now().date() + timedelta(days=1),
            start_time=time(10),
            end_time=time(11),
        )

    def setUp(self):
        self.client.force_login(self.s)

    def test_hidden_tutor(self):
        Profile.objects.filter(user=self.t).update(is_approved=False)
        self.assertEqual(self.client.get("/api/courses/").json(), [])
        self.assertEqual(self.client.get(f"/tutors/{self.t.pk}/").status_code, 404)
        self.assertEqual(
            self.client.post("/api/bookings/", {"slot": self.slot.pk}).status_code, 400
        )

    def test_enrollment(self):
        for _ in range(2):
            self.client.post(reverse("enroll", args=[self.c.pk]))
        e = Enrollment.objects.get()
        self.assertEqual(e.progress, 0)
        self.client.post(reverse("study", args=[self.two.pk]))
        self.assertEqual(e.progress, 0)
        for i, l in enumerate([self.one, self.two], 1):
            url = reverse("study", args=[l.pk])
            self.assertContains(self.client.get(url), "Exercise")
            self.client.post(url)
            self.assertEqual(e.progress, 50 * i)

    def test_slot_validation(self):
        for day, start, end in [(-2, 8, 9), (0, 11, 10), (0, 9, 11), (0, 10, 12)]:
            with self.assertRaises(ValidationError):
                AvailabilitySlot(
                    tutor=self.t,
                    date=self.slot.date + timedelta(days=day),
                    start_time=time(start),
                    end_time=time(end),
                ).full_clean()
        AvailabilitySlot(
            tutor=self.t, date=self.slot.date, start_time=time(11), end_time=time(12)
        ).full_clean()

    def test_late(self):
        with patch("tutoring.models.local_now", return_value=self.slot.start):
            with self.assertRaises(ValidationError):
                Booking.reserve(self.s, self.slot.pk, "")

    def test_api(self):
        url = "/api/bookings/"
        data = {"slot": self.slot.pk}
        self.assertEqual(self.client.post(url, data).status_code, 201)
        self.assertEqual(self.client.post(url, data).status_code, 400)
        self.assertEqual(self.client.get(url).json()[0]["slot"], self.slot.pk)
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(url).json(), [])
        self.assertEqual(
            self.client.post(
                reverse("change", args=[Booking.objects.get().pk]),
                {"status": "cancelled"},
            ).status_code,
            404,
        )
        self.client.force_login(self.t)
        self.assertEqual(self.client.get(url).status_code, 403)

    def test_cancel(self):
        b = Booking.reserve(self.s, self.slot.pk, "")
        b.change(self.t, "cancelled")
        with self.assertRaises(ValidationError):
            b.change(self.t, "confirmed")
        b = Booking.reserve(self.other, self.slot.pk, "")
        b.change(self.t, "confirmed")
        b.change(self.other, "cancelled")
        Booking.reserve(self.s, self.slot.pk, "")

    def test_lifecycle(self):
        b = Booking.reserve(self.s, self.slot.pk, "")
        url = reverse("review", args=[b.pk])
        self.client.post(url, {"rating": 4})
        self.assertFalse(Review.objects.exists())
        for actor, target in [
            (self.s, "confirmed"),
            (self.t, "done"),
            (self.other, "cancelled"),
        ]:
            with self.assertRaises(ValidationError):
                b.change(actor, target)
        b.change(self.t, "confirmed")
        with self.assertRaises(ValidationError):
            b.change(self.t, "done")
        with patch("tutoring.models.local_now", return_value=self.slot.end):
            with self.assertRaises(ValidationError):
                b.change(self.s, "cancelled")
            b.change(self.t, "done")
        with self.assertRaises(ValidationError):
            b.change(self.t, "pending")
        self.client.post(url, {"rating": 6})
        self.assertFalse(Review.objects.exists())
        for n in [4, 2]:
            self.client.post(url, {"rating": n})
        self.assertEqual(Review.objects.get().rating, 4)
        self.assertContains(self.client.get("/tutors/"), "4.0")

    def test_permissions(self):
        self.assertEqual(self.client.get("/create/").status_code, 403)
        self.client.logout()
        self.assertEqual(
            self.client.post(reverse("enroll", args=[self.c.pk])).status_code, 302
        )
        self.assertEqual(self.client.get("/api/bookings/").status_code, 403)
        Profile.objects.filter(user=self.other).update(role="tutor")
        self.client.force_login(self.other)
        for name, pk in [("edit", self.c.pk), ("edit_slot", self.slot.pk)]:
            self.assertEqual(self.client.get(reverse(name, args=[pk])).status_code, 404)

    def test_pages(self):
        self.client.post(reverse("favorite", args=[self.c.pk]))
        self.assertContains(self.client.get("/library/"), "Python")
        self.assertEqual(
            len(self.client.get(f"/api/courses/{self.c.pk}/").json()["lessons"]), 2
        )
        for url in [
            "/",
            "/profile/",
            "/tutors/",
            f"/tutors/{self.t.pk}/",
            f"/courses/{self.c.pk}/",
            "/bookings/",
        ]:
            self.assertEqual(self.client.get(url).status_code, 200)
        self.client.force_login(self.t)
        for url in [
            "/dashboard/",
            "/create/",
            "/slots/new/",
            f"/edit/{self.c.pk}/new/",
        ]:
            self.assertEqual(self.client.get(url).status_code, 200)

    def test_register(self):
        value = secrets.token_urlsafe(24)
        self.client.logout()
        self.client.post(
            "/register/",
            dict(
                username="newteacher",
                role="tutor",
                password1=value,
                password2=value,
                is_approved=True,
            ),
        )

        self.assertFalse(Profile.objects.get(user__username="newteacher").is_approved)

    def test_public_catalogue_without_session(self):
        self.client.logout()
        url = f"/api/courses/{self.c.pk}/"
        self.assertEqual(self.client.get("/api/courses/").json()[0]["id"], self.c.pk)
        lessons = self.client.get(url).json()["lessons"]
        self.assertEqual([x["order"] for x in lessons], [1, 2])
        self.assertEqual(set(lessons[0]), {"id", "title", "order"})
        Course.objects.update(is_published=False)
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.get("/api/courses/").json(), [])

    def test_booking_json(self):
        url = "/api/bookings/"
        for data in [
            {},
            {"slot": 0},
            {"slot": 99999},
            {"slot": self.slot.pk, "status": "done"},
            {"slot": self.slot.pk, "note": "x" * 301},
        ]:
            self.assertEqual(
                self.client.post(
                    url, data, content_type="application/json"
                ).status_code,
                400,
            )
        self.assertFalse(Booking.objects.exists())
        data = {"slot": self.slot.pk, "note": "Lists"}
        response = self.client.post(url, data, content_type="application/json")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(
            response.json(), dict(data, id=Booking.objects.get().pk, status="pending")
        )
        self.assertEqual(self.client.get(url).json(), [response.json()])

    def test_nonstudent_access(self):
        admin = User.objects.create_user("staff", is_staff=True)
        for user in (None, admin, self.t):
            self.client.logout()
            if user:
                self.client.force_login(user)
            url = "/api/bookings/"
            self.assertEqual(self.client.get(url).status_code, 403)
            self.assertEqual(
                self.client.post(url, {"slot": self.slot.pk}).status_code, 403
            )
            for url in (
                f"/book/{self.slot.pk}/",
                "/review/1/",
                f"/courses/{self.c.pk}/enroll/",
            ):
                result = self.client.post(url)
                self.assertEqual(result.status_code, 403 if user else 302)
                if not user:
                    self.assertTrue(result.url.startswith("/login/"))
        self.assertFalse(Booking.objects.exists())

    def test_csrf_and_method(self):
        from django.test import Client

        browser = Client(enforce_csrf_checks=True)
        browser.force_login(self.s)
        url = "/api/bookings/"
        data = {"slot": self.slot.pk}
        self.assertEqual(browser.post(url, data).status_code, 403)
        browser.get("/profile/", secure=True)
        token = browser.cookies["csrftoken"].value
        self.assertEqual(
            browser.post(url, data, HTTP_X_CSRFTOKEN=token).status_code, 201
        )
        self.assertEqual(self.client.delete(url).status_code, 405)
        self.assertEqual(self.client.get(f"/book/{self.slot.pk}/").status_code, 405)

    def test_lesson_ownership(self):
        self.assertEqual(self.client.get(f"/lessons/{self.one.pk}/").status_code, 404)
        self.assertEqual(self.client.post("/slots/new/").status_code, 403)
        Profile.objects.filter(user=self.other).update(role="tutor")
        self.client.force_login(self.other)
        for url in (
            f"/remove/{self.c.pk}/",
            f"/remove/{self.c.pk}/{self.one.pk}/",
            f"/edit/{self.c.pk}/{self.one.pk}/",
            f"/slots/{self.slot.pk}/",
        ):
            self.assertEqual(self.client.post(url).status_code, 404)
        self.assertEqual(self.c.lessons.count(), 2)

    def test_tutor_crud(self):
        self.client.force_login(self.t)
        data = dict(
            title="Web lab",
            category=self.c.category_id,
            price="10",
            description="Exercises",
            level="Beginner",
            is_published="on",
        )
        self.assertEqual(self.client.post("/create/", data).status_code, 302)
        c = Course.objects.get(title="Web lab", tutor=self.t)
        path = f"/edit/{c.pk}/"
        self.client.post(path, dict(data, title="Web lab II"))
        c.refresh_from_db()
        self.assertEqual(c.title, "Web lab II")
        lesson = dict(title="Forms", order=1, content="HTML")
        for _ in range(2):
            self.client.post(path + "new/", lesson)
        item = c.lessons.get()
        self.client.post(path + f"{item.pk}/", dict(lesson, title="CSRF"))
        item.refresh_from_db()
        self.assertEqual(item.title, "CSRF")
        self.client.post(f"/remove/{c.pk}/{item.pk}/")
        self.assertFalse(c.lessons.exists())
        self.client.post(f"/remove/{c.pk}/")
        self.assertFalse(Course.objects.filter(pk=c.pk).exists())

    def test_search_pagination_activity(self):
        cat = Category.objects.create(name="Other")
        for i in range(7):
            Course.objects.create(
                tutor=self.t,
                title=f"Lab {i}",
                category=cat,
                level="Beginner",
                price=0,
                is_published=True,
            )
        page = self.client.get("/", {"q": "lab", "category": cat.pk, "page": 2})
        self.assertEqual(len(page.context["items"]), 1)
        self.assertContains(page, "Lab 0")
        self.assertNotContains(page, "Python")
        self.assertIsNotNone(Profile.objects.get(user=self.s).last_activity)

    def test_session_boundaries_and_ownership(self):
        b = Booking.reserve(self.s, self.slot.pk, "")
        b.change(self.t, "confirmed")
        with patch("tutoring.models.local_now", return_value=self.slot.start):
            for actor in (self.s, self.t):
                with self.assertRaises(ValidationError):
                    b.change(actor, "cancelled")
        with patch("tutoring.models.local_now", return_value=self.slot.end):
            b.change(self.t, "done")
        self.client.force_login(self.other)
        self.assertEqual(
            self.client.post(f"/review/{b.pk}/", {"rating": 5}).status_code, 404
        )
        self.assertFalse(Review.objects.exists())
        self.client.force_login(self.t)
        self.client.post(
            f"/slots/{self.slot.pk}/",
            {"date": self.slot.date, "start_time": "12:00", "end_time": "13:00"},
        )
        self.slot.refresh_from_db()
        self.assertEqual(self.slot.start_time, time(10))

    def test_no_matches_keeps_search_form(self):
        page = self.client.get("/", {"q": "not-in-catalogue"})
        self.assertContains(page, 'name="q"')
        self.assertNotContains(page, "Favorites")

    def test_admin_approval_and_withdrawal(self):
        staff = User.objects.create_user("moderator", is_staff=True, is_superuser=True)
        Profile.objects.filter(user=self.t).update(is_approved=False)
        self.assertEqual(
            self.client.post(f"/courses/{self.c.pk}/enroll/").status_code, 404
        )
        self.client.force_login(staff)
        self.client.post(
            "/admin/accounts/profile/",
            {
                "action": "approve",
                "_selected_action": [self.t.profile.pk, self.s.profile.pk],
            },
        )
        self.assertTrue(Profile.objects.get(user=self.t).is_approved)
        self.assertFalse(Profile.objects.get(user=self.s).is_approved)
        self.assertEqual(self.client.get("/dashboard/").status_code, 403)
        self.client.force_login(self.s)
        self.client.post(f"/courses/{self.c.pk}/enroll/")
        self.assertEqual(Enrollment.objects.count(), 1)
        Profile.objects.filter(user=self.t).update(is_approved=False)
        self.assertEqual(self.client.get(f"/lessons/{self.one.pk}/").status_code, 404)
        self.assertNotContains(self.client.get("/library/"), "Python")
