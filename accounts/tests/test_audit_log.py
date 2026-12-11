import pytest
from django.core.exceptions import PermissionDenied

from accounts.models import AccountAuditLog, Tier
from accounts.services import change_tier
from conftest import make_user

pytestmark = pytest.mark.django_db


def test_tier_change_writes_one_audit_record():
    archivist = make_user(tier=Tier.MODERATOR)
    traveler = make_user(tier=Tier.PENDING)

    change_tier(archivist, traveler, Tier.VIEWER)

    traveler.refresh_from_db()
    assert traveler.tier == Tier.VIEWER
    record = AccountAuditLog.objects.get()
    assert record.action == AccountAuditLog.Action.TIER_CHANGED
    assert record.actor == archivist
    assert record.target == traveler
    assert record.old_tier == Tier.PENDING
    assert record.new_tier == Tier.VIEWER
    assert record.timestamp is not None


def test_refused_tier_change_writes_nothing():
    scribe = make_user(tier=Tier.CONTRIBUTOR)
    traveler = make_user(tier=Tier.PENDING)

    with pytest.raises(PermissionDenied):
        change_tier(scribe, traveler, Tier.VIEWER)

    traveler.refresh_from_db()
    assert traveler.tier == Tier.PENDING
    assert not AccountAuditLog.objects.exists()


def test_setting_the_same_tier_writes_nothing():
    archivist = make_user(tier=Tier.MODERATOR)
    reader = make_user(tier=Tier.VIEWER)

    change_tier(archivist, reader, Tier.VIEWER)

    assert not AccountAuditLog.objects.exists()
