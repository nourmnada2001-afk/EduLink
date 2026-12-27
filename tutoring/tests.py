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
        self.client.logout()
        self.client.post(
            "/register/",
            dict(
                username="newteacher",
                role="tutor",
                password1="Test-password-875",
                password2="Test-password-875",
                is_approved=True,
            ),
        )
        self.assertFalse(Profile.objects.get(user__username="newteacher").is_approved)
