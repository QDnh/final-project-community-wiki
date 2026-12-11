import pytest

from accounts.models import Tier
from accounts.permissions import can_change_tier, can_create_entry
from conftest import make_user

pytestmark = pytest.mark.django_db

# Expected answer for every actor tier against every target tier (different users).
# Only Archivists may change tiers, and only on non-Archivists.
TIER_CHANGE_RULES = [
    (actor, target, actor == Tier.MODERATOR and target != Tier.MODERATOR)
    for actor in Tier
    for target in Tier
]


@pytest.mark.parametrize(("actor_tier", "target_tier", "allowed"), TIER_CHANGE_RULES)
def test_can_change_tier_by_tier(actor_tier, target_tier, allowed):
    actor = make_user(tier=actor_tier)
    target = make_user(tier=target_tier)

    assert can_change_tier(actor, target) is allowed


@pytest.mark.parametrize("tier", list(Tier))
def test_nobody_can_change_their_own_tier(tier):
    user = make_user(tier=tier)

    assert can_change_tier(user, user) is False


def test_superuser_cannot_change_own_tier():
    superuser = make_user(tier=Tier.PENDING, is_superuser=True, is_staff=True)

    assert can_change_tier(superuser, superuser) is False


@pytest.mark.parametrize("target_tier", list(Tier))
def test_superuser_can_change_any_other_users_tier(target_tier):
    superuser = make_user(tier=Tier.PENDING, is_superuser=True, is_staff=True)
    target = make_user(tier=target_tier)

    assert can_change_tier(superuser, target) is True


def test_archivist_cannot_change_a_superusers_tier():
    archivist = make_user(tier=Tier.MODERATOR)
    superuser = make_user(tier=Tier.PENDING, is_superuser=True, is_staff=True)

    assert can_change_tier(archivist, superuser) is False


def test_inactive_archivist_cannot_change_tiers():
    archivist = make_user(tier=Tier.MODERATOR, is_active=False)
    target = make_user(tier=Tier.PENDING)

    assert can_change_tier(archivist, target) is False


# --- Creating entries ---


@pytest.mark.parametrize("tier", list(Tier))
def test_can_create_entry_needs_scribe_or_above(tier):
    assert can_create_entry(make_user(tier=tier)) is (tier >= Tier.CONTRIBUTOR)


def test_inactive_scribe_cannot_create_entries():
    assert can_create_entry(make_user(tier=Tier.CONTRIBUTOR, is_active=False)) is False


def test_superuser_can_create_entries_whatever_their_stored_tier():
    assert can_create_entry(make_user(tier=Tier.PENDING, is_superuser=True)) is True


def test_anonymous_user_cannot_create_entries():
    from django.contrib.auth.models import AnonymousUser

    assert can_create_entry(AnonymousUser()) is False
