from django.contrib import admin
from .models import Profile

admin.site.site_header = "EduLink administration"


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ["user", "role", "is_approved", "last_activity"]
    search_fields = ["user__username", "specialization"]
    list_filter = ["role", "is_approved"]
    readonly_fields = ["user", "role", "last_activity"]
    actions = ["approve"]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    @admin.action(description="Approve selected tutors")
    def approve(self, request, queryset):
        count = queryset.filter(role="tutor").update(is_approved=True)
        self.message_user(request, f"Approved {count} tutors.")
