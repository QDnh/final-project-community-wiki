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


def can_edit_entry(user, entry):
    """True if `user` may edit `entry`.

    Archivists can edit any entry. Otherwise the user must be a Scribe or above *and*
    the poster or one of the authors. The tier is checked every time, so a demoted
    poster or author loses the right and gets it back if re-promoted.
    """
    if not user.is_authenticated:
        return False
    if user.has_tier(Tier.MODERATOR):
        return True
    if not user.has_tier(Tier.CONTRIBUTOR):
        return False
    return entry.poster_id == user.pk or entry.authors.filter(pk=user.pk).exists()


def _is_poster_or_archivist(user, entry):
    """Archivists, or a poster who is still a Scribe or above."""
    if not user.is_authenticated:
        return False
    if user.has_tier(Tier.MODERATOR):
        return True
    return user.has_tier(Tier.CONTRIBUTOR) and entry.poster_id == user.pk


def can_delete_entry(user, entry):
    """True if `user` may delete `entry`: Archivists, or its poster (Scribe and above)."""
    return _is_poster_or_archivist(user, entry)


def can_manage_authors(user, entry):
    """True if `user` may add or remove `entry`'s authors: Archivists, or its poster
    (Scribe and above). Authors cannot change the authors list."""
    return _is_poster_or_archivist(user, entry)


def can_delete_user(actor, target):
    """True if `actor` may (soft-)delete `target`'s account.

    Nobody can delete their own account. Archivists can delete any non-Archivist,
    at any tier, whether or not it has posted. Only a superuser can delete an
    Archivist. An account that is already deleted can't be deleted again.
    """
    if actor.pk == target.pk or target.deleted_at is not None:
        return False
    if not actor.has_tier(Tier.MODERATOR):
        return False
    if target.effective_tier == Tier.MODERATOR:
        return actor.is_superuser
    return True
