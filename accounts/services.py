"""Actions that change accounts. Each one checks permission and writes an audit record."""

from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.utils import timezone

from .models import AccountAuditLog, Tier
from .permissions import can_change_tier, can_delete_user


@transaction.atomic
def change_tier(actor, target, new_tier):
    """Set `target`'s tier on behalf of `actor`, recording it in the audit log.

    Raises PermissionDenied (and changes nothing) if the actor is not allowed.
    Setting the tier a user already has is a no-op and writes no record.
    """
    if not can_change_tier(actor, target):
        raise PermissionDenied("You are not allowed to change this member's tier.")
    new_tier = Tier(new_tier)
    old_tier = Tier(target.tier)
    if new_tier == old_tier:
        return
    target.tier = new_tier
    target.save(update_fields=["tier"])
    AccountAuditLog.objects.create(
        action=AccountAuditLog.Action.TIER_CHANGED,
        actor=actor,
        target=target,
        old_tier=old_tier,
        new_tier=new_tier,
    )


@transaction.atomic
def delete_user(actor, target):
    """Soft-delete `target`'s account on behalf of `actor`, recording it in the audit log.

    The account is deactivated, so it can't sign in, but its record and tier are kept:
    restoring it brings it back exactly as it was. Raises PermissionDenied (and changes
    nothing) if the actor is not allowed.
    """
    if not can_delete_user(actor, target):
        raise PermissionDenied("You are not allowed to delete this account.")
    target.is_active = False
    target.deleted_at = timezone.now()
    target.deleted_by = actor
    target.save(update_fields=["is_active", "deleted_at", "deleted_by"])
    AccountAuditLog.objects.create(
        action=AccountAuditLog.Action.DELETED, actor=actor, target=target
    )


@transaction.atomic
def restore_user(actor, target):
    """Undo a soft delete on behalf of `actor`, recording it in the audit log.

    Only the superuser can restore accounts (in the admin). The tier was never changed,
    so the account comes back exactly as it was. Restoring a live account does nothing.
    """
    if not actor.is_active or not actor.is_superuser:
        raise PermissionDenied("Only the site owner can restore deleted accounts.")
    if target.deleted_at is None:
        return
    target.is_active = True
    target.deleted_at = None
    target.deleted_by = None
    target.save(update_fields=["is_active", "deleted_at", "deleted_by"])
    AccountAuditLog.objects.create(
        action=AccountAuditLog.Action.RESTORED, actor=actor, target=target
    )
