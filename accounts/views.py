from functools import wraps
from django import forms
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.shortcuts import render, redirect
from django.views.decorators.http import require_POST
from .models import Profile


def role_required(*roles):
    def decorate(view):
        @login_required
        @wraps(view)
        def check(request, *args, **kwargs):
            if (
                request.user.is_staff
                or not Profile.objects.filter(
                    user=request.user, role__in=roles
                ).exists()
            ):
                raise PermissionDenied
            return view(request, *args, **kwargs)

        return check

    return decorate


class RegisterForm(UserCreationForm):
    role = forms.ChoiceField(choices=Profile._meta.get_field("role").choices)


def register(request):
    if request.user.is_authenticated:
        return redirect("profile")
    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            user = form.save()
            Profile.objects.create(user=user, role=form.cleaned_data["role"])
        login(request, user)
        messages.success(request, "Account created.")
        return redirect("profile")
    return render(request, "form.html", {"title": "Create account", "form": form})


def signin(request):
    form = AuthenticationForm(request, data=request.POST or None)
    if request.method == "POST" and form.is_valid():
        login(request, form.get_user())
        return redirect("profile")
    return render(request, "form.html", {"title": "Sign in", "form": form})


@require_POST
def signout(request):
    logout(request)
    return redirect("courses")


@login_required
def profile(request):
    if request.user.is_staff:
        return redirect("admin:index")
    p = request.user.profile
    fields = (
        ["specialization", "hourly_rate"] if p.role == "tutor" else ["specialization"]
    )
    form = forms.modelform_factory(Profile, fields=fields)(
        request.POST or None, instance=p
    )
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Profile updated.")
        return redirect("profile")
    return render(
        request,
        "form.html",
        {"form": form, "title": f"{p.user} · {p.role}", "profile": p},
    )
