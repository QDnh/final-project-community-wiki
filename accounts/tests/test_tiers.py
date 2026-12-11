import pytest
from django.urls import reverse

from accounts.models import Tier
from conftest import make_user

pytestmark = pytest.mark.django_db


def test_anonymous_visitor_is_sent_to_login(client):
    response = client.get(reverse("home"))

    assert response.status_code == 302
    assert response.url.startswith(reverse("accounts:login"))


def test_traveler_is_redirected_to_pending_page(client):
    client.force_login(make_user(tier=Tier.PENDING))

    response = client.get(reverse("home"))

    assert response.status_code == 302
    assert response.url == reverse("accounts:pending")


def test_traveler_can_still_reach_password_change_and_logout(client):
    client.force_login(make_user(tier=Tier.PENDING))

    assert client.get(reverse("accounts:password_change")).status_code == 200
    response = client.post(reverse("accounts:logout"))
    assert response.status_code == 302
    assert "_auth_user_id" not in client.session


@pytest.mark.parametrize("tier", [Tier.VIEWER, Tier.CONTRIBUTOR, Tier.MODERATOR])
def test_approved_members_can_see_home(client, tier):
    client.force_login(make_user(tier=tier))

    assert client.get(reverse("home")).status_code == 200


def test_approved_member_visiting_pending_page_goes_home(client):
    client.force_login(make_user(tier=Tier.VIEWER))

    response = client.get(reverse("accounts:pending"))

    assert response.status_code == 302
    assert response.url == reverse("home")


def test_superuser_counts_as_archivist():
    superuser = make_user(tier=Tier.PENDING, is_superuser=True, is_staff=True)

    assert superuser.effective_tier == Tier.MODERATOR
    assert superuser.has_tier(Tier.MODERATOR)


def test_inactive_user_fails_tier_checks():
    user = make_user(tier=Tier.MODERATOR, is_active=False)

    assert not user.has_tier(Tier.VIEWER)


def test_tier_labels_are_themed():
    assert [t.label for t in Tier] == ["Traveler", "Reader", "Scribe", "Archivist"]
