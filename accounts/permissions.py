"""Shared permission helpers, used by both views and templates.

The user's tier is the only source of app permissions. Inactive users fail every check.
"""

from .models import Tier


def can_change_tier(actor, target):
    """True if `actor` may change `target`'s tier.

    Nobody can change their own tier. Archivists can change any non-Archivist
    (including promoting them to Archivist). Only a superuser can change an Archivist.
    """
    if actor.pk == target.pk:
        return False
    if not actor.has_tier(Tier.MODERATOR):
        return False
    if target.effective_tier == Tier.MODERATOR:
        return actor.is_superuser
    return True


def can_create_entry(user):
    """True if `user` may create entries: Scribe and above."""
    return user.is_authenticated and user.has_tier(Tier.CONTRIBUTOR)
