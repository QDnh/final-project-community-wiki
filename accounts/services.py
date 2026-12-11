"""Actions that change accounts. Each one checks permission and writes an audit record."""

from django.core.exceptions import PermissionDenied
from django.db import transaction

from .models import AccountAuditLog, Tier
from .permissions import can_change_tier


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
