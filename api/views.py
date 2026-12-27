from django.db import IntegrityError
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404
from rest_framework import serializers, permissions
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from courses.models import Course, Lesson, published
from tutoring.models import Booking


class LessonSerializer(serializers.ModelSerializer):
    class Meta:
        model = Lesson
        fields = ["id", "title", "order"]


class CourseSerializer(serializers.ModelSerializer):
    tutor = serializers.StringRelatedField()
    category = serializers.StringRelatedField()

    class Meta:
        model = Course
        fields = ["id", "title", "description", "category", "level", "price", "tutor"]


class DetailSerializer(CourseSerializer):
    lessons = LessonSerializer(many=True)

    class Meta(CourseSerializer.Meta):
        fields = CourseSerializer.Meta.fields + ["lessons"]


class BookingSerializer(serializers.ModelSerializer):
    slot = serializers.IntegerField(source="slot_id", min_value=1, max_value=2**63 - 1)

    class Meta:
        model = Booking
        fields = ["id", "slot", "note", "status"]
        read_only_fields = ["status"]


class StudentOnly(permissions.BasePermission):
    def has_permission(self, request, view):
        return (
            not request.user.is_staff
            and getattr(getattr(request.user, "profile", None), "role", None)
            == "student"
        )


@api_view(["GET"])
def courses(request):
    return Response(CourseSerializer(published(), many=True).data)


@api_view(["GET"])
def detail(request, pk):
    return Response(DetailSerializer(get_object_or_404(published(), pk=pk)).data)


@api_view(["GET", "POST"])
@permission_classes([StudentOnly])
def bookings(request):
    if request.method == "GET":
        return Response(
            BookingSerializer(
                Booking.objects.filter(student=request.user), many=True
            ).data
        )
    form = BookingSerializer(data=request.data)
    form.is_valid(raise_exception=True)
    if set(request.data) - {"slot", "note"}:
        return Response({"detail": "Only slot and note are accepted."}, status=400)
    try:
        item = Booking.reserve(
            request.user,
            form.validated_data["slot_id"],
            form.validated_data.get("note", ""),
        )
    except (ValidationError, IntegrityError):
        return Response({"detail": "Unavailable slot."}, status=400)
    return Response(BookingSerializer(item).data, status=201)
