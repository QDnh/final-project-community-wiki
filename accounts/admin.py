from django.contrib import admin, messages
from django.contrib.auth.admin import UserAdmin

from .models import AccountAuditLog, Tier, User
from .services import restore_user


class DeletedAccountFilter(admin.SimpleListFilter):
    """Filter accounts by whether they were deleted in the app."""

    title = "deleted"
    parameter_name = "deleted"

    def lookups(self, request, model_admin):
        return [("yes", "Deleted"), ("no", "Not deleted")]

    def queryset(self, request, queryset):
        if self.value() == "yes":
            return queryset.filter(deleted_at__isnull=False)
        if self.value() == "no":
            return queryset.filter(deleted_at__isnull=True)
        return queryset


@admin.register(User)
class WikiUserAdmin(UserAdmin):
    list_display = ("email", "username", "tier", "is_active", "is_staff", "deleted_at")
    list_filter = (DeletedAccountFilter, "tier", "is_active", "is_staff", "is_superuser")
    search_fields = ("email", "username")
    ordering = ("email",)
    actions = ["restore_users"]
    readonly_fields = ("deleted_at", "deleted_by")
    fieldsets = UserAdmin.fieldsets + (("Wiki", {"fields": ("tier", "deleted_at", "deleted_by")}),)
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

    # --- Restoring and permanently deleting ---------------------------------------
    # A permanent delete is refused by the database while the account is still the
    # poster of any entry (deleted entries included); Django's delete page lists them.

    def get_deleted_objects(self, objs, request):
        # Live entries can't be deleted in the admin, so Django would report a missing
        # permission instead of naming the entries that protect the account. When
        # anything is protected, show that list instead: those entries block the delete.
        to_delete, model_count, perms_needed, protected = super().get_deleted_objects(objs, request)
        if protected:
            perms_needed = set()
        return to_delete, model_count, perms_needed, protected

    def has_restore_permission(self, request):
        """Only the superuser can undo account deletions."""
        return request.user.is_superuser

    def has_delete_permission(self, request, obj=None):
        """Only the superuser can permanently delete accounts."""
        return request.user.is_superuser

    @admin.action(description="Restore selected deleted accounts", permissions=["restore"])
    def restore_users(self, request, queryset):
        deleted = list(queryset.filter(deleted_at__isnull=False))
        for account in deleted:
            restore_user(request.user, account)
        self.message_user(request, f"Restored {len(deleted)} accounts.", messages.SUCCESS)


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
