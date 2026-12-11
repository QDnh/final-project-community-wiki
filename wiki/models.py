from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils import timezone
from django.utils.text import slugify


class EntryType(models.Model):
    """A category of entry, such as Character or Location."""

    name = models.CharField(max_length=50, unique=True)
    # Generated once from the first name and never changed, so renaming keeps URLs working.
    slug = models.SlugField(max_length=60, unique=True, editable=False)
    suggested_labels = models.TextField(
        blank=True,
        help_text="Infobox labels suggested for new entries of this type, one per line.",
    )

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = self._unique_slug()
        super().save(*args, **kwargs)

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

    @property
    def slug(self):
        """A cosmetic slug of the name. The ID alone identifies the entry."""
        return slugify(self.name) or "entry"
