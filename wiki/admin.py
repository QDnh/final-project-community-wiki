from django.contrib import admin

from .forms import EntryAdminForm
from .models import Entry, EntryType


@admin.register(EntryType)
class EntryTypeAdmin(admin.ModelAdmin):
    list_display = ("name", "slug")
    readonly_fields = ("slug",)
    search_fields = ("name",)


@admin.register(Entry)
class EntryAdmin(admin.ModelAdmin):
    form = EntryAdminForm
    list_display = ("name", "entry_type", "poster", "created_at", "deleted_at")
    list_filter = ("entry_type",)
    search_fields = ("name", "summary")
    filter_horizontal = ("creators", "authors")
    readonly_fields = ("poster", "created_at", "updated_at")
    fields = (
        "name",
        "entry_type",
        "summary",
        "image",
        "body",
        "infobox",
        "creators",
        "other_creators",
        "authors",
        "poster",
        "created_at",
        "updated_at",
    )

    def get_queryset(self, request):
        # The admin sees soft-deleted entries too.
        return Entry.all_objects.select_related("entry_type", "poster")

    def save_model(self, request, obj, form, change):
        # The poster is whoever first saves the entry, and never changes afterwards.
        if not change:
            obj.poster = request.user
        super().save_model(request, obj, form, change)

    def save_related(self, request, form, formsets, change):
        # Creators and authors are saved here, so the revision snapshot comes after them.
        # The admin wraps the whole save in one transaction.
        super().save_related(request, form, formsets, change)
        form.instance.save_revision(editor=request.user)
