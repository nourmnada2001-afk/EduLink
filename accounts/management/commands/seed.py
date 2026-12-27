import secrets
from datetime import timedelta, time
from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth.models import User
from django.db import transaction
from django.utils import timezone
from accounts.models import Profile
from courses.models import Course, Category, Lesson
from tutoring.models import AvailabilitySlot


class Command(BaseCommand):
    help = "Populate an empty demonstration database."

    @transaction.atomic
    def handle(self, *args, **kwargs):
        if User.objects.exists():
            raise CommandError(
                "Use an empty database to avoid changing existing users."
            )
        for name in ("admin", "student", "tutor"):
            password = secrets.token_urlsafe(14)
            user = User.objects.create_user(
                name,
                password=password,
                is_staff=name == "admin",
                is_superuser=name == "admin",
            )
            self.stdout.write(f"{name}: {password}")
            if name != "admin":
                Profile.objects.create(
                    user=user, role=name, is_approved=name == "tutor"
                )
        tutor = user
        profile = tutor.profile
        profile.specialization = "Web development"
        profile.hourly_rate = 15
        profile.save()
        topics = [
            (
                "Python essentials",
                "Python",
                "Variables",
                "Bind a value with price = 12. Print price * 3 to find the cost of three books.",
                "Lists",
                "Create scores = [7, 8, 9]. Calculate the average using sum(scores) / len(scores).",
            ),
            (
                "HTML for beginners",
                "Web",
                "Headings",
                "Create one h1 for the page title and an h2 for each section.",
                "Links",
                "Add an anchor with an href attribute. Use descriptive text for its label.",
            ),
            (
                "CSS layout",
                "Web",
                "Flexbox",
                "Set display: flex on a navigation container. Add gap: 12px to separate links.",
                "Wrapping",
                "Set flex-wrap: wrap. Resize your browser and observe when the last item moves.",
            ),
            (
                "Django models",
                "Python",
                "Fields",
                "Define a Book model with a title CharField and max_length=100.",
                "Migrations",
                "Run makemigrations to generate schema operations, then migrate to apply them.",
            ),
            (
                "Database design",
                "Data",
                "Primary keys",
                "Pick a unique identifier for each student. Two students may share a name.",
                "Foreign keys",
                "Store the student ID in each booking to connect it to its owner.",
            ),
            (
                "JavaScript events",
                "Web",
                "Selection",
                "Use document.querySelector('button') to select the first button.",
                "Clicks",
                "Attach a click listener with addEventListener and update a paragraph using textContent.",
            ),
            (
                "SQL queries",
                "Data",
                "Selecting rows",
                "Try SELECT title FROM courses_course to list all titles.",
                "Filtering",
                "Add WHERE price = 0 to return only free courses.",
            ),
        ]
        for title, category, first, text, second, more in topics:
            cat, _ = Category.objects.get_or_create(name=category)
            course = Course.objects.create(
                tutor=tutor,
                category=cat,
                title=title,
                description=f"Practice {first.lower()} and {second.lower()} in two short exercises.",
                price=0,
                level="Beginner",
                is_published=True,
            )
            for order, (label, content) in enumerate(
                [(first, text), (second, more)], 1
            ):
                Lesson.objects.create(
                    course=course, title=label, content=content, order=order
                )
        for day in range(1, 8):
            AvailabilitySlot.objects.create(
                tutor=tutor,
                date=timezone.localdate() + timedelta(days=day),
                start_time=time(14),
                end_time=time(15),
            )
