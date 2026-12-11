from django.contrib.auth.models import AbstractUser, UserManager
from django.db import models


class Tier(models.IntegerChoices):
    """Access tiers. Code names say what a tier does; labels use the themed names."""

    PENDING = 0, "Traveler"
    VIEWER = 1, "Reader"
    CONTRIBUTOR = 2, "Scribe"
    MODERATOR = 3, "Archivist"


class EmailUserManager(UserManager):
    """User manager that treats email (the login field) case-insensitively."""

    def get_by_natural_key(self, email):
        # Login looks users up through this method, so "Bob@X.com" finds bob@x.com.
        return self.get(email__iexact=email)

    def _create_user(self, username, email, password, **extra_fields):
        if not email:
            raise ValueError("An email address is required.")
        return super()._create_user(username, email.lower(), password, **extra_fields)

    def create_superuser(self, username, email=None, password=None, **extra_fields):
        # Superusers already count as Archivists; store that tier too so it reads correctly.
        extra_fields.setdefault("tier", Tier.MODERATOR)
        return super().create_superuser(username, email, password, **extra_fields)

    def pending_travelers(self):
        """Active accounts waiting for approval. Superusers are never pending."""
        return self.filter(tier=Tier.PENDING, is_active=True, is_superuser=False)


class User(AbstractUser):
    """A member account. Members sign in with their email; the username is public."""

    email = models.EmailField("email address", unique=True)
    tier = models.IntegerField(choices=Tier.choices, default=Tier.PENDING)
    # Soft delete: the account is also deactivated, so it can't sign in. The record (and
    # so its email and username) is kept until the superuser deletes it permanently.
    deleted_at = models.DateTimeField(null=True, blank=True)
    deleted_by = models.ForeignKey(
        "self", on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["username"]

    objects = EmailUserManager()

    def save(self, *args, **kwargs):
        self.email = self.email.lower()
        super().save(*args, **kwargs)

    @property
    def effective_tier(self):
        """The tier used for permission checks. Superusers always count as Archivists."""
        if self.is_superuser:
            return Tier.MODERATOR
        return Tier(self.tier)

    def has_tier(self, required_tier):
        """True if this user is active and at least the given tier."""
        return self.is_active and self.effective_tier >= required_tier

    def __str__(self):
        return self.username


class AccountAuditLog(models.Model):
    """One record per tier change, account deletion or account restore."""

    class Action(models.TextChoices):
        TIER_CHANGED = "tier_changed", "Tier changed"
        DELETED = "deleted", "Deleted"
        RESTORED = "restored", "Restored"

    action = models.CharField(max_length=20, choices=Action.choices)
    # SET_NULL so the superuser can still permanently delete an account later.
    target = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, related_name="audit_records"
    )
    actor = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, related_name="audit_actions"
    )
    timestamp = models.DateTimeField(auto_now_add=True)
    old_tier = models.IntegerField(choices=Tier.choices, null=True, blank=True)
    new_tier = models.IntegerField(choices=Tier.choices, null=True, blank=True)

    class Meta:
        ordering = ["-timestamp"]
        verbose_name = "account audit record"

    def __str__(self):
        return f"{self.get_action_display()}: {self.target} by {self.actor}"
