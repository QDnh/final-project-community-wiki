import pytest
from django.urls import reverse

from accounts.models import AccountAuditLog, Tier, User
from conftest import PASSWORD, make_user

pytestmark = pytest.mark.django_db

HTMX = {"HX-Request": "true"}


def test_htmx_approve_updates_row_and_shows_toast(client):
    archivist = make_user(tier=Tier.MODERATOR)
    traveler = make_user(tier=Tier.PENDING, username="UserA")
    client.force_login(archivist)

    response = client.post(
        reverse("accounts:user_tier", args=[traveler.pk]), {"tier": Tier.VIEWER}, headers=HTMX
    )

    assert response.status_code == 200
    html = response.content.decode()
    # Only the updated row comes back, not a whole page.
    assert f'id="user-{traveler.pk}"' in html
    assert "<html" not in html
    # The toast is appended as an out-of-band swap into the toast container.
    assert 'id="toasts" hx-swap-oob="beforeend"' in html
    assert "UserA approved as Reader" in html
    traveler.refresh_from_db()
    assert traveler.tier == Tier.VIEWER


def test_tier_change_without_htmx_redirects_to_user_list(client):
    archivist = make_user(tier=Tier.MODERATOR)
    traveler = make_user(tier=Tier.PENDING)
    client.force_login(archivist)

    response = client.post(reverse("accounts:user_tier", args=[traveler.pk]), {"tier": 2})

    assert response.status_code == 302
    assert response.url == reverse("accounts:user_list")
    traveler.refresh_from_db()
    assert traveler.tier == Tier.CONTRIBUTOR


def test_archivist_cannot_change_another_archivist(client):
    archivist = make_user(tier=Tier.MODERATOR)
    other = make_user(tier=Tier.MODERATOR)
    client.force_login(archivist)

    response = client.post(
        reverse("accounts:user_tier", args=[other.pk]), {"tier": Tier.VIEWER}, headers=HTMX
    )

    assert response.status_code == 403
    other.refresh_from_db()
    assert other.tier == Tier.MODERATOR


def test_archivist_cannot_change_own_tier(client):
    archivist = make_user(tier=Tier.MODERATOR)
    client.force_login(archivist)

    response = client.post(reverse("accounts:user_tier", args=[archivist.pk]), {"tier": 1})

    assert response.status_code == 403


def test_unknown_tier_value_is_rejected(client):
    archivist = make_user(tier=Tier.MODERATOR)
    traveler = make_user(tier=Tier.PENDING)
    client.force_login(archivist)

    response = client.post(reverse("accounts:user_tier", args=[traveler.pk]), {"tier": "9"})

    assert response.status_code == 400


@pytest.mark.parametrize("tier", [Tier.VIEWER, Tier.CONTRIBUTOR])
def test_non_archivists_cannot_use_user_management(client, tier):
    client.force_login(make_user(tier=tier))
    traveler = make_user(tier=Tier.PENDING)

    assert client.get(reverse("accounts:user_list")).status_code == 403
    response = client.post(reverse("accounts:user_tier", args=[traveler.pk]), {"tier": 1})
    assert response.status_code == 403


def test_user_list_separates_pending_travelers_from_members(client):
    archivist = make_user(tier=Tier.MODERATOR)
    traveler = make_user(tier=Tier.PENDING, username="newcomer")
    reader = make_user(tier=Tier.VIEWER, username="reader")
    client.force_login(archivist)

    response = client.get(reverse("accounts:user_list"))

    assert response.status_code == 200
    assert list(response.context["pending_users"]) == [traveler]
    assert reader in response.context["members"]
    assert traveler not in response.context["members"]
    assert "Set tier" in response.content.decode()


def test_navbar_badge_counts_pending_travelers_for_archivists(client):
    make_user(tier=Tier.PENDING)
    make_user(tier=Tier.PENDING)
    client.force_login(make_user(tier=Tier.MODERATOR))

    response = client.get(reverse("home"))

    assert response.context["pending_count"] == 2
    assert 'id="pending-badge"' in response.content.decode()


def test_navbar_badge_is_hidden_from_non_archivists(client):
    make_user(tier=Tier.PENDING)
    client.force_login(make_user(tier=Tier.CONTRIBUTOR))

    response = client.get(reverse("home"))

    assert 'id="pending-badge"' not in response.content.decode()


def test_full_page_request_shows_messages_without_oob_swap(client):
    archivist = make_user(tier=Tier.MODERATOR)
    traveler = make_user(tier=Tier.PENDING, username="UserB")
    client.force_login(archivist)

    response = client.post(
        reverse("accounts:user_tier", args=[traveler.pk]), {"tier": 1}, follow=True
    )

    html = response.content.decode()
    assert "UserB approved as Reader" in html
    assert "hx-swap-oob" not in html


def test_admin_tier_edit_is_audit_logged(client):
    superuser = make_user(tier=Tier.PENDING, is_superuser=True, is_staff=True)
    target = make_user(tier=Tier.PENDING)
    client.force_login(superuser)
    url = reverse("admin:accounts_user_change", args=[target.pk])
    data = {
        "email": target.email,
        "username": target.username,
        "tier": Tier.CONTRIBUTOR,
        "is_active": "on",
        "date_joined_0": "2026-01-01",
        "date_joined_1": "00:00:00",
    }

    response = client.post(url, data)

    assert response.status_code == 302
    record = AccountAuditLog.objects.get()
    assert (record.actor, record.target) == (superuser, target)
    assert (record.old_tier, record.new_tier) == (Tier.PENDING, Tier.CONTRIBUTOR)


def test_audit_log_is_read_only_in_admin(client):
    client.force_login(make_user(tier=Tier.PENDING, is_superuser=True, is_staff=True))

    assert client.get(reverse("admin:accounts_accountauditlog_changelist")).status_code == 200
    assert client.get(reverse("admin:accounts_accountauditlog_add")).status_code == 403


def test_navbar_badge_does_not_count_superusers(client):
    make_user(tier=Tier.PENDING)
    # A superuser whose stored tier is still the Traveler default must not be counted.
    superuser = make_user(tier=Tier.PENDING, is_superuser=True, is_staff=True)
    client.force_login(superuser)
    response = client.get(reverse("home"))

    assert response.context["pending_count"] == 1


def test_createsuperuser_stores_archivist_tier():
    superuser = User.objects.create_superuser(
        email="owner@example.com", username="owner", password=PASSWORD
    )

    assert superuser.tier == Tier.MODERATOR
