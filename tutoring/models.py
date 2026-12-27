from datetime import datetime
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models, transaction
from django.utils import timezone


def local_now():
    return timezone.localtime().replace(tzinfo=None)


class AvailabilitySlot(models.Model):
    tutor = models.ForeignKey(User, on_delete=models.CASCADE)
    date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()

    class Meta:
        ordering = ["date", "start_time"]

    def __str__(self):
        return (
            f"{self.tutor} · {self.date} {self.start_time:%H:%M}–{self.end_time:%H:%M}"
        )

    @property
    def start(self):
        return datetime.combine(self.date, self.start_time)

    @property
    def end(self):
        return datetime.combine(self.date, self.end_time)

    def clean(self):
        if not all([self.date, self.start_time, self.end_time, self.tutor_id]):
            return
        if self.start <= local_now() or self.end <= self.start:
            raise ValidationError("Choose a future session with a later end time.")
        if (
            AvailabilitySlot.objects.filter(
                tutor=self.tutor,
                date=self.date,
                start_time__lt=self.end_time,
                end_time__gt=self.start_time,
            )
            .exclude(pk=self.pk)
            .exists()
        ):
            raise ValidationError("This overlaps another session.")
        if self.pk and self.booking_set.exists():
            raise ValidationError("A slot with booking history cannot be edited.")


class Booking(models.Model):
    student = models.ForeignKey(User, on_delete=models.CASCADE)
    slot = models.ForeignKey(AvailabilitySlot, on_delete=models.PROTECT)
    note = models.CharField(max_length=300, blank=True)
    status = models.CharField(
        max_length=12,
        default="pending",
        choices=[(s, s) for s in ("pending", "confirmed", "done", "cancelled")],
    )
    # MySQL permits several NULLs, so cancelled bookings keep their history.
    active = models.BooleanField(default=True, null=True, editable=False)

    class Meta:
        unique_together = [("slot", "active")]

    @staticmethod
    @transaction.atomic
    def reserve(student, slot_id, note):
        slot = (
            AvailabilitySlot.objects.select_for_update()
            .filter(
                pk=slot_id,
                tutor__profile__role="tutor",
                tutor__profile__is_approved=True,
                tutor__is_active=True,
            )
            .first()
        )
        if (
            not slot
            or slot.start <= local_now()
            or slot.booking_set.filter(active=True).exists()
        ):
            raise ValidationError("This time is no longer available.")
        if student.profile.role != "student":
            raise ValidationError("Students only.")
        return Booking.objects.create(student=student, slot=slot, note=note)

    @transaction.atomic
    def change(self, user, target):
        current = Booking.objects.select_for_update().get(pk=self.pk)
        tutor = user.pk == current.slot.tutor_id
        student = user.pk == current.student_id
        now = local_now()
        if current.status == "pending":
            allowed = (target == "confirmed" and tutor) or (
                target == "cancelled" and (student or tutor)
            )
        elif current.status == "confirmed":
            allowed = (target == "done" and tutor and now >= current.slot.end) or (
                target == "cancelled"
                and (student or tutor)
                and now < current.slot.start
            )
        else:
            allowed = False
        if not allowed:
            raise ValidationError("This status change is not allowed at this time.")
        current.status = target
        if target == "cancelled":
            current.active = None
        current.save()


class Review(models.Model):
    booking = models.OneToOneField(Booking, on_delete=models.CASCADE)
    rating = models.IntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    comment = models.TextField(blank=True)
