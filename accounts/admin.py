from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User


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
