from django.contrib import admin
from courses.admin import Inspect
from .models import Booking, Review


@admin.register(Booking)
class BookingAdmin(Inspect):
    list_display = ["student", "slot", "status"]
    list_filter = ["status", "slot__date"]
    search_fields = ["student__username", "slot__tutor__username"]


@admin.register(Review)
class ReviewAdmin(Inspect):
    list_display = ["booking", "rating", "comment"]
    list_filter = ["rating"]
    search_fields = ["comment", "booking__student__username"]
