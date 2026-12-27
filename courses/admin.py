from django.contrib import admin
from .models import Category, Course

admin.site.register(Category)


class Inspect(admin.ModelAdmin):
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Course)
class CourseAdmin(Inspect):
    list_display = ["title", "category", "tutor", "level", "is_published"]
    list_filter = ["category", "level", "is_published"]
    search_fields = ["title", "tutor__username"]
