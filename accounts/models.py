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


class User(AbstractUser):
    """A member account. Members sign in with their email; the username is public."""

    email = models.EmailField("email address", unique=True)
    tier = models.IntegerField(choices=Tier.choices, default=Tier.PENDING)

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
