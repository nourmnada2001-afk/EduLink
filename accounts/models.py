from django.contrib.auth.models import User
from django.db import models
from django.core.validators import MinValueValidator


class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    role = models.CharField(
        max_length=10, choices=[("student", "Student"), ("tutor", "Tutor")]
    )
    is_approved = models.BooleanField(default=False)
    specialization = models.CharField(max_length=100, blank=True)
    hourly_rate = models.DecimalField(
        max_digits=7, decimal_places=2, default=0, validators=[MinValueValidator(0)]
    )
    last_activity = models.DateTimeField(null=True, editable=False)

    def __str__(self):
        return self.user.username
