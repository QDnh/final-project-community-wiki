from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import AccountAuditLog, Tier, User


@admin.register(User)
class WikiUserAdmin(UserAdmin):
    list_display = ("email", "username", "tier", "is_active", "is_staff")
    list_filter = ("tier", "is_active", "is_staff", "is_superuser")
    search_fields = ("email", "username")
    ordering = ("email",)
    fieldsets = UserAdmin.fieldsets + (("Wiki", {"fields": ("tier",)}),)
    add_fieldsets = (
        (None, {"classes": ("wide",), "fields": ("email", "username", "password1", "password2")}),
    )

    def save_model(self, request, obj, form, change):
        """Tier edits made in the admin are audit-logged like those made in the app."""
        super().save_model(request, obj, form, change)
        if change and "tier" in form.changed_data:
            AccountAuditLog.objects.create(
                action=AccountAuditLog.Action.TIER_CHANGED,
                actor=request.user,
                target=obj,
                old_tier=Tier(form.initial["tier"]),
                new_tier=Tier(obj.tier),
            )


@admin.register(AccountAuditLog)
class AccountAuditLogAdmin(admin.ModelAdmin):
    """Read-only history of tier changes, account deletions and restores."""

    list_display = ("timestamp", "action", "target", "actor", "old_tier", "new_tier")
    list_filter = ("action", "actor", "target")
    date_hierarchy = "timestamp"

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
