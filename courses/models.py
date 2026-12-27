from django.contrib.auth.models import User
from django.db import models
from django.core.validators import MinValueValidator


class Category(models.Model):
    name = models.CharField(max_length=80, unique=True)

    def __str__(self):
        return self.name


class Course(models.Model):
    tutor = models.ForeignKey(User, on_delete=models.CASCADE)
    category = models.ForeignKey(Category, on_delete=models.PROTECT)
    title = models.CharField(max_length=120)
    description = models.TextField()
    level = models.CharField(
        max_length=15,
        choices=[(x, x) for x in ("Beginner", "Intermediate", "Advanced")],
    )
    price = models.DecimalField(
        max_digits=7, decimal_places=2, validators=[MinValueValidator(0)]
    )
    is_published = models.BooleanField(default=False)
    students = models.ManyToManyField(
        User, through="Enrollment", related_name="studying"
    )

    def __str__(self):
        return self.title


def published():
    return (
        Course.objects.filter(
            is_published=True,
            tutor__profile__role="tutor",
            tutor__profile__is_approved=True,
            tutor__is_active=True,
        )
        .select_related("category", "tutor")
        .order_by("-pk")
    )


class Lesson(models.Model):
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="lessons")
    title = models.CharField(max_length=120)
    content = models.TextField()
    video_url = models.URLField(blank=True)
    order = models.PositiveIntegerField()

    class Meta:
        ordering = ["order"]
        unique_together = [("course", "order")]

    def __str__(self):
        return self.title


class Enrollment(models.Model):
    student = models.ForeignKey(User, on_delete=models.CASCADE)
    course = models.ForeignKey(Course, on_delete=models.CASCADE)
    completed_lessons = models.ManyToManyField(Lesson, blank=True)

    class Meta:
        unique_together = [("student", "course")]

    @property
    def progress(self):
        total = self.course.lessons.count()
        return (
            round(
                100 * self.completed_lessons.filter(course=self.course).count() / total,
                2,
            )
            if total
            else 0
        )
