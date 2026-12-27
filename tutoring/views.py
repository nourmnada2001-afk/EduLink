from django import forms
from django.contrib import messages
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import transaction, IntegrityError
from django.db.models import Avg, Q
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST
from accounts.views import role_required
from .models import AvailabilitySlot, Booking, Review, local_now


def tutors(request, pk=None):
    people = User.objects.filter(
        profile__role="tutor", profile__is_approved=True, is_active=True
    ).annotate(score=Avg("availabilityslot__booking__review__rating"))
    if not pk:
        return render(request, "tutors.html", {"people": people})
    person = get_object_or_404(people, pk=pk)
    now = local_now()
    slots = person.availabilityslot_set.filter(
        Q(date__gt=now.date()) | Q(date=now.date(), start_time__gt=now.time())
    ).exclude(booking__active=True)
    reviews = Review.objects.filter(booking__slot__tutor=person)
    return render(
        request, "person.html", {"person": person, "slots": slots, "reviews": reviews}
    )


@role_required("tutor")
def dashboard(request):
    user = request.user
    bookings = Booking.objects.filter(slot__tutor=user)
    score = bookings.aggregate(avg=Avg("review__rating"))["avg"]
    return render(
        request,
        "dashboard.html",
        {
            "courses": user.course_set.all(),
            "slots": user.availabilityslot_set.all(),
            "count": bookings.count(),
            "score": score,
        },
    )


@role_required("tutor")
@transaction.atomic
def slot(request, pk=None):
    owner = User.objects.select_for_update().get(pk=request.user.pk)
    item = (
        get_object_or_404(AvailabilitySlot, tutor=owner, pk=pk)
        if pk
        else AvailabilitySlot(tutor=owner)
    )
    clock = forms.TimeInput(attrs={"type": "time"})
    form = forms.modelform_factory(
        AvailabilitySlot,
        fields=["date", "start_time", "end_time"],
        widgets={
            "date": forms.DateInput(attrs={"type": "date"}),
            "start_time": clock,
            "end_time": clock,
        },
    )(request.POST or None, instance=item)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Availability saved.")
        return redirect("dashboard")
    return render(request, "form.html", {"form": form, "title": "Session time · Gaza"})


@role_required("student")
@require_POST
def book(request, pk):
    note = request.POST.get("note", "").strip()
    try:
        if len(note) > 300:
            raise ValidationError("Note must be at most 300 characters.")
        Booking.reserve(request.user, pk, note)
    except ValidationError as e:
        messages.error(request, e.messages[0])
    except IntegrityError:
        messages.error(request, "Already booked.")
    else:
        messages.success(request, "Booking requested.")
    return redirect("bookings")


def own(user):
    if user.profile.role == "student":
        return Booking.objects.filter(student=user)
    return Booking.objects.filter(slot__tutor=user)


@role_required("student", "tutor")
def bookings(request):
    return render(
        request,
        "bookings.html",
        {
            "items": own(request.user).order_by("-slot__date", "-slot__start_time"),
            "now": local_now(),
        },
    )


@role_required("student", "tutor")
@require_POST
def change(request, pk):
    item = get_object_or_404(own(request.user), pk=pk)
    try:
        item.change(request.user, request.POST.get("status"))
    except ValidationError as e:
        messages.error(request, e.messages[0])
    else:
        messages.success(request, "Booking updated.")
    return redirect("bookings")


@role_required("student")
@transaction.atomic
def review(request, pk):
    item = get_object_or_404(own(request.user).select_for_update(), pk=pk)
    if item.status != "done" or hasattr(item, "review"):
        messages.error(request, "Only completed, unreviewed sessions can be rated.")
        return redirect("bookings")
    form = forms.modelform_factory(
        Review,
        fields=["rating", "comment"],
        widgets={"rating": forms.Select(choices=[(i, i) for i in range(1, 6)])},
    )(request.POST or None, instance=Review(booking=item))
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Review published.")
        return redirect("bookings")
    return render(
        request, "form.html", {"title": f"Review {item.slot.tutor}", "form": form}
    )
