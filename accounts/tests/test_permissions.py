import pytest
from django.utils import timezone

from accounts.models import Tier
from accounts.permissions import (
    can_change_tier,
    can_create_entry,
    can_delete_entry,
    can_delete_user,
    can_edit_entry,
    can_manage_authors,
)
from conftest import make_entry, make_user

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


# --- Editing entries ---

# Every tier crossed with every relationship to the entry.
# Archivists may edit anything; otherwise a Scribe or above who is the poster or an author.
EDIT_RULES = [
    (tier, role, tier == Tier.MODERATOR or (tier >= Tier.CONTRIBUTOR and role != "unrelated"))
    for tier in Tier
    for role in ("poster", "author", "unrelated")
]


@pytest.mark.parametrize(("tier", "role", "allowed"), EDIT_RULES)
def test_can_edit_entry_by_tier_and_role(tier, role, allowed):
    user = make_user(tier=tier)
    entry = make_entry(poster=user if role == "poster" else None)
    if role == "author":
        entry.authors.add(user)

    assert can_edit_entry(user, entry) is allowed


def test_inactive_poster_and_archivist_cannot_edit():
    poster = make_user(tier=Tier.CONTRIBUTOR, is_active=False)
    entry = make_entry(poster=poster)
    archivist = make_user(tier=Tier.MODERATOR, is_active=False)

    assert can_edit_entry(poster, entry) is False
    assert can_edit_entry(archivist, entry) is False


def test_superuser_can_edit_any_entry_whatever_their_stored_tier():
    superuser = make_user(tier=Tier.PENDING, is_superuser=True)

    assert can_edit_entry(superuser, make_entry()) is True


def test_anonymous_user_cannot_edit_delete_or_manage_authors():
    from django.contrib.auth.models import AnonymousUser

    entry = make_entry()
    for check in (can_edit_entry, can_delete_entry, can_manage_authors):
        assert check(AnonymousUser(), entry) is False


@pytest.mark.parametrize("role", ["poster", "author"])
def test_demoted_poster_or_author_loses_edit_rights_and_regains_them_when_re_promoted(role):
    user = make_user(tier=Tier.CONTRIBUTOR)
    entry = make_entry(poster=user if role == "poster" else None)
    if role == "author":
        entry.authors.add(user)

    user.tier = Tier.VIEWER
    user.save()
    assert can_edit_entry(user, entry) is False

    user.tier = Tier.CONTRIBUTOR
    user.save()
    assert can_edit_entry(user, entry) is True


# --- Deleting entries and managing authors ---

# Archivists may do it on any entry; otherwise only a poster who is a Scribe or above.
# Authors never can.
POSTER_ONLY_RULES = [
    (tier, role, tier == Tier.MODERATOR or (tier >= Tier.CONTRIBUTOR and role == "poster"))
    for tier in Tier
    for role in ("poster", "author", "unrelated")
]


@pytest.mark.parametrize("check", [can_delete_entry, can_manage_authors])
@pytest.mark.parametrize(("tier", "role", "allowed"), POSTER_ONLY_RULES)
def test_delete_and_manage_authors_by_tier_and_role(check, tier, role, allowed):
    user = make_user(tier=tier)
    entry = make_entry(poster=user if role == "poster" else None)
    if role == "author":
        entry.authors.add(user)

    assert check(user, entry) is allowed


@pytest.mark.parametrize("check", [can_delete_entry, can_manage_authors])
def test_inactive_poster_cannot_delete_or_manage_authors(check):
    poster = make_user(tier=Tier.CONTRIBUTOR, is_active=False)

    assert check(poster, make_entry(poster=poster)) is False


@pytest.mark.parametrize("check", [can_delete_entry, can_manage_authors])
def test_superuser_can_delete_and_manage_authors_on_any_entry(check):
    superuser = make_user(tier=Tier.PENDING, is_superuser=True)

    assert check(superuser, make_entry()) is True


# --- Deleting accounts -----------------------------------------------------------------

# Only Archivists may delete accounts, and only non-Archivist ones, at any tier.
USER_DELETE_RULES = [
    (actor, target, actor == Tier.MODERATOR and target != Tier.MODERATOR)
    for actor in Tier
    for target in Tier
]


@pytest.mark.parametrize(("actor_tier", "target_tier", "allowed"), USER_DELETE_RULES)
def test_can_delete_user_by_tier(actor_tier, target_tier, allowed):
    actor = make_user(tier=actor_tier)
    target = make_user(tier=target_tier)

    assert can_delete_user(actor, target) is allowed


def test_a_scribe_who_has_posted_can_still_be_deleted():
    archivist = make_user(tier=Tier.MODERATOR)
    entry = make_entry()

    assert can_delete_user(archivist, entry.poster) is True


@pytest.mark.parametrize("superuser", [False, True])
def test_nobody_can_delete_their_own_account(superuser):
    user = make_user(tier=Tier.MODERATOR, is_superuser=superuser, is_staff=superuser)

    assert can_delete_user(user, user) is False


def test_only_a_superuser_can_delete_an_archivist():
    superuser = make_user(tier=Tier.MODERATOR, is_superuser=True, is_staff=True)
    archivist = make_user(tier=Tier.MODERATOR)

    assert can_delete_user(superuser, archivist) is True
    assert can_delete_user(make_user(tier=Tier.MODERATOR), archivist) is False


def test_a_superuser_counts_as_an_archivist_target():
    superuser = make_user(tier=Tier.PENDING, is_superuser=True, is_staff=True)

    assert can_delete_user(make_user(tier=Tier.MODERATOR), superuser) is False


def test_an_inactive_archivist_cannot_delete_accounts():
    archivist = make_user(tier=Tier.MODERATOR, is_active=False)

    assert can_delete_user(archivist, make_user(tier=Tier.VIEWER)) is False


def test_an_already_deleted_account_cannot_be_deleted_again():
    archivist = make_user(tier=Tier.MODERATOR)
    target = make_user(tier=Tier.VIEWER, is_active=False, deleted_at=timezone.now())

    assert can_delete_user(archivist, target) is False
