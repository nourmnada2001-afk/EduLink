from django.forms import modelform_factory
from django.contrib import messages
from django.core.paginator import Paginator
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST
from accounts.views import role_required
from .models import Course, Lesson, Category, Enrollment, published

student = role_required("student")
tutor = role_required("tutor")


def courses(request):
    items = published()
    q = request.GET.get("q", "").strip()
    category = request.GET.get("category", "")
    if q:
        items = items.filter(title__icontains=q)
    if category.isdecimal() and len(category) < 15:
        items = items.filter(category_id=int(category))
    page = Paginator(items, 6).get_page(request.GET.get("page"))
    return render(
        request,
        "courses.html",
        {
            "items": page,
            "page": page,
            "categories": Category.objects.all(),
            "q": q,
            "category": category,
            "title": "Explore courses",
        },
    )


@student
def library(request):
    return render(
        request,
        "courses.html",
        {
            "title": "My courses",
            "items": published().filter(students=request.user),
            "favorites": published().filter(
                pk__in=request.session.get("favorites", [])
            ),
        },
    )


def detail(request, pk):
    course = get_object_or_404(published(), pk=pk)
    enrollment = None
    if request.user.is_authenticated:
        enrollment = Enrollment.objects.filter(
            student=request.user, course=course
        ).first()
    return render(
        request,
        "detail.html",
        {
            "course": course,
            "enrollment": enrollment,
            "saved": pk in request.session.get("favorites", []),
        },
    )


@student
@require_POST
def favorite(request, pk):
    get_object_or_404(published(), pk=pk)
    ids = request.session.get("favorites", [])
    if pk in ids:
        ids.remove(pk)
    else:
        ids.append(pk)
    request.session["favorites"] = ids
    return redirect("detail", pk)


@student
@require_POST
def enroll(request, pk):
    course = get_object_or_404(published(), pk=pk)
    _, created = Enrollment.objects.get_or_create(student=request.user, course=course)
    messages.info(request, "Enrollment complete." if created else "Already enrolled.")
    return redirect("detail", pk)


@student
def study(request, pk):
    lesson = get_object_or_404(Lesson, pk=pk, course__in=published())
    enrollment = get_object_or_404(
        Enrollment, student=request.user, course=lesson.course
    )
    if (
        lesson.course.lessons.filter(order__lt=lesson.order)
        .exclude(pk__in=enrollment.completed_lessons.all())
        .exists()
    ):
        messages.error(request, "Finish the earlier lessons first.")
        return redirect("detail", lesson.course_id)
    if request.method == "POST":
        enrollment.completed_lessons.add(lesson)
        messages.success(request, "Lesson completed.")
        return redirect("detail", lesson.course_id)
    return render(request, "study.html", {"lesson": lesson})


@tutor
def manage(request, course_id=None, lesson_id=None, remove=False, lesson_mode=False):
    course = (
        get_object_or_404(Course, pk=course_id, tutor=request.user)
        if course_id
        else Course(tutor=request.user)
    )
    if lesson_mode:
        item = (
            get_object_or_404(Lesson, pk=lesson_id, course=course)
            if lesson_id
            else Lesson(course=course)
        )
        fields = ["title", "order", "content", "video_url"]
    else:
        item = course
        fields = ["title", "description", "category", "level", "price", "is_published"]
    if remove:
        if request.method == "POST":
            item.delete()
            messages.success(request, "Deleted.")
            return redirect("dashboard")
        return render(
            request, "form.html", {"title": f"Delete {item}?", "delete": True}
        )
    form = modelform_factory(type(item), fields=fields)(
        request.POST or None, instance=item
    )
    if request.method == "POST" and form.is_valid():
        if (
            lesson_mode
            and course.lessons.filter(order=item.order).exclude(pk=item.pk).exists()
        ):
            form.add_error("order", "Order already in use.")
        else:
            form.save()
            messages.success(request, "Saved.")
            return redirect("dashboard")
    return render(
        request,
        "form.html",
        {
            "title": ("Edit " if item.pk else "Add ") + item._meta.model_name,
            "form": form,
        },
    )
