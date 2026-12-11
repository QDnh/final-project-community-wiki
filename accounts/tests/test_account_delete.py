import pytest
from django.core.exceptions import PermissionDenied
from django.urls import reverse

from accounts.models import AccountAuditLog, Tier, User
from accounts.services import delete_user
from conftest import PASSWORD, make_entry, make_user

pytestmark = pytest.mark.django_db


def test_deleting_an_account_deactivates_it_keeps_its_tier_and_logs_it(client):
    archivist = make_user(tier=Tier.MODERATOR)
    scribe = make_user(tier=Tier.CONTRIBUTOR, email="gone@example.com")

    delete_user(archivist, scribe)

    scribe.refresh_from_db()
    assert scribe.is_active is False
    assert scribe.tier == Tier.CONTRIBUTOR
    assert scribe.deleted_by == archivist
    assert scribe.deleted_at is not None
    record = AccountAuditLog.objects.get()
    assert record.action == AccountAuditLog.Action.DELETED
    assert record.actor == archivist
    assert record.target == scribe
    # The account can no longer sign in.
    assert client.login(username="gone@example.com", password=PASSWORD) is False


def test_a_refused_delete_changes_nothing_and_writes_no_record():
    archivist = make_user(tier=Tier.MODERATOR)
    other_archivist = make_user(tier=Tier.MODERATOR)

    with pytest.raises(PermissionDenied):
        delete_user(archivist, other_archivist)

    other_archivist.refresh_from_db()
    assert other_archivist.is_active is True
    assert other_archivist.deleted_at is None
    assert not AccountAuditLog.objects.exists()
    assert User.objects.count() == 2


# --- The Delete action on the Members page --------------------------------------------

HTMX = {"HTTP_HX_REQUEST": "true"}


def delete_url(user):
    return reverse("accounts:user_delete", args=[user.pk])


@pytest.mark.parametrize("tier", [Tier.PENDING, Tier.VIEWER, Tier.CONTRIBUTOR])
def test_archivist_deletes_a_non_archivist_of_any_tier_and_the_row_goes(client, tier):
    archivist = make_user(tier=Tier.MODERATOR)
    target = make_user(tier=tier)
    if tier == Tier.CONTRIBUTOR:
        make_entry(poster=target)  # Having posted doesn't stop a delete.
    client.force_login(archivist)

    response = client.post(delete_url(target), **HTMX)

    assert response.status_code == 200
    assert f'id="user-{target.pk}"' not in response.content.decode()
    assert "account was deleted" in response.content.decode()  # The toast.
    target.refresh_from_db()
    assert target.is_active is False
    assert target.tier == tier
    assert AccountAuditLog.objects.get().action == AccountAuditLog.Action.DELETED


def test_deleting_an_archivist_or_yourself_is_a_403(client):
    archivist = make_user(tier=Tier.MODERATOR)
    other_archivist = make_user(tier=Tier.MODERATOR)
    client.force_login(archivist)

    assert client.post(delete_url(other_archivist)).status_code == 403
    assert client.post(delete_url(archivist)).status_code == 403
    assert User.objects.filter(is_active=True).count() == 2
    assert not AccountAuditLog.objects.exists()


def test_a_scribe_cannot_delete_accounts(client):
    client.force_login(make_user(tier=Tier.CONTRIBUTOR))
    reader = make_user(tier=Tier.VIEWER)

    assert client.post(delete_url(reader)).status_code == 403
    reader.refresh_from_db()
    assert reader.is_active is True


def test_deleting_needs_a_post(client):
    client.force_login(make_user(tier=Tier.MODERATOR))

    assert client.get(delete_url(make_user())).status_code == 405


def test_delete_buttons_show_only_where_allowed(client):
    archivist = make_user(tier=Tier.MODERATOR)
    reader = make_user(tier=Tier.VIEWER)
    other_archivist = make_user(tier=Tier.MODERATOR)
    client.force_login(archivist)

    html = client.get(reverse("accounts:user_list")).content.decode()

    assert delete_url(reader) in html
    assert delete_url(other_archivist) not in html
    assert delete_url(archivist) not in html


def test_deleted_accounts_leave_the_member_list_and_pending_count(client):
    archivist = make_user(tier=Tier.MODERATOR)
    traveler = make_user(tier=Tier.PENDING, username="spammer")
    reader = make_user(tier=Tier.VIEWER, username="departed")
    delete_user(archivist, traveler)
    delete_user(archivist, reader)
    client.force_login(archivist)

    response = client.get(reverse("accounts:user_list"))

    assert response.context["pending_count"] == 0
    assert "spammer" not in response.content.decode()
    assert "departed" not in response.content.decode()


# --- Reserved email and username -------------------------------------------------------


def signup(client, email, username):
    return client.post(
        reverse("accounts:signup"),
        {"email": email, "username": username, "password1": PASSWORD, "password2": PASSWORD},
    )


def test_a_deleted_accounts_email_and_username_stay_reserved(client):
    archivist = make_user(tier=Tier.MODERATOR)
    gone = make_user(email="gone@example.com", username="gone")
    delete_user(archivist, gone)

    by_email = signup(client, "Gone@Example.com", "someone-new").content.decode()
    by_name = signup(client, "new@example.com", "gone").content.decode()

    assert "This email address is already in use." in by_email
    assert "contact an Archivist" in by_email
    assert "This username is already in use." in by_name
    for html in (by_email, by_name):
        assert "deleted" not in html.lower()
    assert User.objects.count() == 2
