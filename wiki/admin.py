import dataclasses

from django.contrib import admin, messages
from django.contrib.admin.actions import delete_selected
from django.contrib.admin.options import ActionLocation
from django.urls import reverse
from django.utils import timezone
from django.utils.formats import date_format
from django.utils.html import format_html_join
from django.utils.safestring import mark_safe

from .forms import EntryAdminForm
from .models import Entry, EntryType, Revision, delete_unused_image_files, image_files_of


class DeletedFilter(admin.SimpleListFilter):
    """Filter entries by whether they were deleted in the app."""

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


@admin.register(EntryType)
class EntryTypeAdmin(admin.ModelAdmin):
    list_display = ("name", "slug")
    readonly_fields = ("slug",)
    search_fields = ("name",)


@admin.register(Entry)
class EntryAdmin(admin.ModelAdmin):
    form = EntryAdminForm
    list_display = ("name", "entry_type", "poster", "created_at", "deleted_at", "deleted_by")
    list_filter = (DeletedFilter, "entry_type")
    actions = ["restore_entries", "permanently_delete_entries"]
    search_fields = ("name", "summary")
    filter_horizontal = ("creators", "authors")
    readonly_fields = (
        "poster",
        "created_at",
        "updated_at",
        "deleted_at",
        "deleted_by",
        "revision_history",
    )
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
        "deleted_at",
        "deleted_by",
        "revision_history",
    )

    @admin.display(description="revisions")
    def revision_history(self, obj):
        """Links to each revision, newest first. Restore one from the revisions list."""
        if obj.pk is None:
            return "-"
        return format_html_join(
            mark_safe("<br>"),
            '<a href="{}">Revision {}</a>: {} by {}, {}',
            (
                (
                    reverse("admin:wiki_revision_change", args=[r.pk]),
                    r.number,
                    r.name,
                    r.editor or "unknown",
                    date_format(timezone.localtime(r.created_at), "DATETIME_FORMAT"),
                )
                for r in obj.revisions.select_related("editor")
            ),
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

    # --- Restoring and permanently deleting ---------------------------------------

    def has_restore_permission(self, request):
        """Only the superuser can undo deletions."""
        return request.user.is_superuser

    def has_delete_permission(self, request, obj=None):
        """Permanent deletion takes two steps: an entry must be deleted in the app first."""
        if obj is not None and obj.deleted_at is None:
            return False
        return request.user.is_superuser

    def get_actions(self, request, action_location=ActionLocation.CHANGE_LIST):
        # Django's delete_selected is replaced by permanently_delete_entries, which skips
        # entries that are not deleted. It takes over the name "delete_selected" because
        # Django's confirmation page always posts that action name back.
        actions = super().get_actions(request, action_location=action_location)
        actions.pop("delete_selected", None)
        ours = actions.pop("permanently_delete_entries", None)
        if ours is not None:
            actions["delete_selected"] = dataclasses.replace(ours, name="delete_selected")
        return actions

    @admin.action(description="Restore selected deleted entries", permissions=["restore"])
    def restore_entries(self, request, queryset):
        deleted = queryset.filter(deleted_at__isnull=False)
        for entry in deleted:
            entry.restore()
        self.message_user(request, f"Restored {len(deleted)} entries.", messages.SUCCESS)

    @admin.action(description="Permanently delete selected deleted entries", permissions=["delete"])
    def permanently_delete_entries(self, request, queryset):
        deleted = queryset.filter(deleted_at__isnull=False)
        skipped = queryset.count() - deleted.count()
        if skipped and not request.POST.get("post"):
            self.message_user(
                request,
                f"Skipped {skipped} entries that are not deleted. Delete them in the app first.",
                messages.WARNING,
            )
        if not deleted.exists():
            return None
        # Django's own confirmation page and delete, limited to deleted entries.
        return delete_selected(self, request, deleted)

    def delete_model(self, request, obj):
        files = image_files_of([obj])
        super().delete_model(request, obj)
        delete_unused_image_files(files)

    def delete_queryset(self, request, queryset):
        files = image_files_of(list(queryset))
        super().delete_queryset(request, queryset)
        delete_unused_image_files(files)


@admin.register(Revision)
class RevisionAdmin(admin.ModelAdmin):
    """Read-only history. The superuser can restore a revision (which writes a new one)
    or delete revisions as a failsafe for data that must be removed."""

    list_display = ("entry_name", "number", "name", "editor", "created_at")
    list_select_related = ("entry", "editor")
    search_fields = ("entry__name", "name")
    actions = ["restore_revision"]
    fields = (
        "entry",
        "number",
        "editor",
        "created_at",
        "name",
        "entry_type",
        "summary",
        "image",
        "body",
        "infobox",
        "creators",
        "other_creators",
        "authors",
    )

    @admin.display(description="entry", ordering="entry__name")
    def entry_name(self, obj):
        # The entry's current name; the revision's own name may be older.
        return obj.entry.name

    def get_queryset(self, request):
        # Revisions of soft-deleted entries are listed too.
        return Revision.objects.all()

    def has_add_permission(self, request):
        return False  # Only saving an entry writes revisions.

    def has_change_permission(self, request, obj=None):
        return False  # History is never edited.

    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser

    def has_restore_permission(self, request):
        return request.user.is_superuser

    @admin.action(description="Restore the selected revision", permissions=["restore"])
    def restore_revision(self, request, queryset):
        if queryset.count() != 1:
            self.message_user(request, "Select exactly one revision to restore.", messages.ERROR)
            return
        revision = queryset.select_related("entry").get()
        new = revision.restore(editor=request.user)
        self.message_user(
            request,
            f'"{revision.entry.name}" restored to revision {revision.number} '
            f"(saved as revision {new.number}).",
            messages.SUCCESS,
        )

    def delete_model(self, request, obj):
        files = {obj.image.name}
        super().delete_model(request, obj)
        delete_unused_image_files(files)

    def delete_queryset(self, request, queryset):
        files = set(queryset.values_list("image", flat=True))
        super().delete_queryset(request, queryset)
        delete_unused_image_files(files)
