from django.conf import settings
from django.db import models, transaction
from django.urls import reverse
from django.utils import timezone
from django.utils.text import slugify

from .images import UploadedImageField


class EntryType(models.Model):
    """A category of entry, such as Character or Location."""

    name = models.CharField(max_length=50, unique=True)
    # Generated once from the first name and never changed, so renaming keeps URLs working.
    slug = models.SlugField(max_length=60, unique=True, editable=False)
    suggested_labels = models.TextField(
        blank=True,
        help_text="Infobox labels suggested for new entries of this type, one per line.",
    )
    # Shown for entries of this type that have no image of their own.
    icon = UploadedImageField("default icon", upload_to="type_icons/", blank=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = self._unique_slug()
        super().save(*args, **kwargs)

    def infobox_template(self):
        """The suggested labels as blank "Label: " lines, to pre-fill a new entry's infobox."""
        labels = [line.strip() for line in self.suggested_labels.splitlines() if line.strip()]
        return "".join(f"{label}: \n" for label in labels)

    def _unique_slug(self):
        base = slugify(self.name) or "type"
        slug, n = base, 2
        while EntryType.objects.filter(slug=slug).exists():
            slug = f"{base}-{n}"
            n += 1
        return slug


class EntryManager(models.Manager):
    """The default manager: hides soft-deleted entries."""

    def get_queryset(self):
        return super().get_queryset().filter(deleted_at__isnull=True)


class Entry(models.Model):
    """One wiki entry about part of the shared universe."""

    name = models.CharField(max_length=150)  # Not unique: variants may share a name.
    entry_type = models.ForeignKey(
        EntryType, on_delete=models.PROTECT, related_name="entries", verbose_name="type"
    )
    summary = models.CharField(max_length=300)
    body = models.TextField(blank=True)
    infobox = models.TextField(blank=True)
    # Replaced files are kept, because older revisions still refer to them.
    image = UploadedImageField(upload_to="entries/%Y/%m/", blank=True)

    # In-universe creators: linked member accounts and/or free text.
    creators = models.ManyToManyField(
        settings.AUTH_USER_MODEL, blank=True, related_name="created_entries"
    )
    other_creators = models.CharField("other creators", max_length=200, blank=True)

    # The account that put the entry on the wiki. Set once, never changed.
    poster = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="posted_entries"
    )
    # Extra editors chosen by the poster. Never includes the poster.
    authors = models.ManyToManyField(
        settings.AUTH_USER_MODEL, blank=True, related_name="authored_entries"
    )

    created_at = models.DateTimeField(auto_now_add=True)
    # Set whenever a revision is saved; "sort by date edited" uses it.
    updated_at = models.DateTimeField(default=timezone.now)

    deleted_at = models.DateTimeField(null=True, blank=True)
    deleted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
    )

    all_objects = models.Manager()  # Includes soft-deleted entries, for the admin and ownership.
    objects = EntryManager()  # Hides soft-deleted entries. The default (see Meta).

    class Meta:
        ordering = ["name", "pk"]
        verbose_name_plural = "entries"
        default_manager_name = "objects"

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("wiki:entry_detail", kwargs={"pk": self.pk, "slug": self.slug})

    def soft_delete(self, user):
        """Hide the entry from the app, recording who deleted it and when."""
        self.deleted_at = timezone.now()
        self.deleted_by = user
        self.save(update_fields=["deleted_at", "deleted_by"])

    def restore(self):
        """Undo a soft delete."""
        self.deleted_at = None
        self.deleted_by = None
        self.save(update_fields=["deleted_at", "deleted_by"])

    def current_revision_number(self):
        """The number of the newest revision, or 0 if there are none yet."""
        return self.revisions.aggregate(models.Max("number"))["number__max"] or 0

    def save_revision(self, editor):
        """Store a full copy of the current content as the next revision.

        Call after the entry and its creators and authors lists are saved. Also sets the
        last-updated timestamp, which "sort by date edited" uses.
        """
        revision = Revision.objects.create(
            entry=self,
            number=self.current_revision_number() + 1,
            editor=editor,
            name=self.name,
            entry_type=self.entry_type,
            summary=self.summary,
            body=self.body,
            infobox=self.infobox,
            image=self.image.name,  # A reference to the stored file, not a copy.
            other_creators=self.other_creators,
        )
        revision.creators.set(self.creators.all())
        revision.authors.set(self.authors.all())
        self.updated_at = revision.created_at
        Entry.all_objects.filter(pk=self.pk).update(updated_at=self.updated_at)
        return revision

    def author_candidates(self):
        """Members who may be added as authors: active Scribes and above (superusers
        included) who are not the poster and not already authors."""
        from accounts.models import Tier, User

        return (
            User.objects.filter(is_active=True)
            .filter(models.Q(tier__gte=Tier.CONTRIBUTOR) | models.Q(is_superuser=True))
            .exclude(pk=self.poster_id)
            .exclude(pk__in=self.authors.values("pk"))
        )

    @property
    def slug(self):
        """A cosmetic slug of the name. The ID alone identifies the entry."""
        return slugify(self.name) or "entry"


class Revision(models.Model):
    """A full copy of an entry's content, written on every create and edit.

    Revisions are history: the app only adds them. The superuser can delete one in
    the admin as a failsafe for data that must be removed.
    """

    entry = models.ForeignKey(Entry, on_delete=models.CASCADE, related_name="revisions")
    number = models.PositiveIntegerField()
    editor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="revisions",
    )
    created_at = models.DateTimeField(default=timezone.now)

    # The content snapshot.
    name = models.CharField(max_length=150)
    # SET_NULL so an old revision never blocks deleting a type that entries no longer use.
    entry_type = models.ForeignKey(
        EntryType, on_delete=models.SET_NULL, null=True, related_name="+", verbose_name="type"
    )
    summary = models.CharField(max_length=300)
    body = models.TextField(blank=True)
    infobox = models.TextField(blank=True)
    # A reference to the image file the entry had at this revision (the file is not copied).
    image = UploadedImageField(upload_to="entries/%Y/%m/", blank=True)
    creators = models.ManyToManyField(settings.AUTH_USER_MODEL, blank=True, related_name="+")
    other_creators = models.CharField("other creators", max_length=200, blank=True)
    authors = models.ManyToManyField(settings.AUTH_USER_MODEL, blank=True, related_name="+")

    class Meta:
        ordering = ["-number"]
        constraints = [
            models.UniqueConstraint(fields=["entry", "number"], name="unique_revision_number")
        ]

    def __str__(self):
        return f"{self.name} (revision {self.number})"

    def restore(self, editor):
        """Put this revision's content back on the entry, saved as a new revision.

        History is never rewritten: the restore is itself the newest revision.
        """
        entry = self.entry
        with transaction.atomic():
            entry.name = self.name
            if self.entry_type_id:  # Kept as it is if the old type no longer exists.
                entry.entry_type_id = self.entry_type_id
            entry.summary = self.summary
            entry.body = self.body
            entry.infobox = self.infobox
            entry.image = self.image.name  # The old file was kept, so this restores it.
            entry.other_creators = self.other_creators
            entry.save()
            entry.creators.set(self.creators.all())
            entry.authors.set(self.authors.exclude(pk=entry.poster_id))
            return entry.save_revision(editor=editor)


def delete_unused_image_files(names):
    """Delete each stored image file that no entry or revision refers to any more.

    Called after a permanent delete of entries or revisions. The files are removed only
    once the database change is committed, so a rolled-back delete never loses a file.
    """
    names = {name for name in names if name}

    def delete_files():
        for name in names:
            in_use = (
                Entry.all_objects.filter(image=name).exists()
                or Revision.objects.filter(image=name).exists()
            )
            if not in_use:
                Entry._meta.get_field("image").storage.delete(name)

    transaction.on_commit(delete_files)


def image_files_of(entries):
    """The names of every image file the given entries and their revisions use."""
    return set(
        Entry.all_objects.filter(pk__in=[e.pk for e in entries]).values_list("image", flat=True)
    ) | set(Revision.objects.filter(entry__in=entries).values_list("image", flat=True))
