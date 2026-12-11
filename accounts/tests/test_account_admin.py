import pytest
from django.contrib.auth.models import Permission
from django.urls import reverse

from accounts.models import AccountAuditLog, Tier, User
from accounts.services import delete_user
from conftest import make_entry, make_user

pytestmark = pytest.mark.django_db


@pytest.fixture
def superuser():
    return make_user(tier=Tier.MODERATOR, is_staff=True, is_superuser=True)


def user_action(client, action, users):
    """Run an admin list action on the given accounts, as the admin's own form does."""
    data = {"action": action, "_selected_action": [u.pk for u in users], "index": 0}
    return client.post(reverse("admin:accounts_user_changelist"), data)


def test_the_restore_action_brings_an_account_back_unchanged_and_logs_it(client, superuser):
    archivist = make_user(tier=Tier.MODERATOR)
    scribe = make_user(tier=Tier.CONTRIBUTOR)
    delete_user(archivist, scribe)
    client.force_login(superuser)

    user_action(client, "restore_users", [scribe])

    scribe.refresh_from_db()
    assert scribe.is_active is True
    assert scribe.tier == Tier.CONTRIBUTOR
    assert scribe.deleted_at is None
    assert scribe.deleted_by is None
    record = AccountAuditLog.objects.filter(action=AccountAuditLog.Action.RESTORED).get()
    assert record.actor == superuser
    assert record.target == scribe


def test_only_the_superuser_can_restore_accounts(client):
    archivist = make_user(tier=Tier.MODERATOR, is_staff=True)
    reader = make_user(tier=Tier.VIEWER)
    delete_user(archivist, reader)
    # A staff Archivist with every admin permission still can't restore.
    archivist.user_permissions.set(Permission.objects.all())
    client.force_login(archivist)

    user_action(client, "restore_users", [reader])

    reader.refresh_from_db()
    assert reader.is_active is False
    assert not AccountAuditLog.objects.filter(action=AccountAuditLog.Action.RESTORED).exists()


def test_permanently_deleting_an_account_that_posted_an_entry_is_refused(client, superuser):
    poster = make_user(tier=Tier.CONTRIBUTOR)
    make_entry(name="Aria Vell", poster=poster)
    make_entry(name="The Glass Tower", poster=poster).soft_delete(superuser)  # Still counts.
    delete_user(superuser, poster)
    client.force_login(superuser)
    url = reverse("admin:accounts_user_delete", args=[poster.pk])

    page = client.get(url).content.decode()
    response = client.post(url, {"post": "yes"})

    # Django's "protected objects" page, naming each entry that blocks the delete.
    assert "protected" in page.lower()
    assert "permission" not in page.lower()
    assert "Aria Vell" in page
    assert "The Glass Tower" in page
    assert response.status_code == 200
    assert User.objects.filter(pk=poster.pk).exists()


def test_the_bulk_delete_also_names_the_entries_that_block_it(client, superuser):
    poster = make_user(tier=Tier.CONTRIBUTOR)
    make_entry(name="Aria Vell", poster=poster)
    client.force_login(superuser)

    page = user_action(client, "delete_selected", [poster]).content.decode()

    assert "Aria Vell" in page
    assert "permission" not in page.lower()
    assert User.objects.filter(pk=poster.pk).exists()


def test_permanently_deleting_an_account_without_entries_frees_its_email(client, superuser):
    reader = make_user(tier=Tier.VIEWER, email="free@example.com")
    delete_user(superuser, reader)
    client.force_login(superuser)

    client.post(reverse("admin:accounts_user_delete", args=[reader.pk]), {"post": "yes"})

    assert not User.objects.filter(email="free@example.com").exists()


def test_the_deleted_filter_lists_only_deleted_accounts(client, superuser):
    gone = make_user(username="gone-member")
    make_user(username="live-member")
    delete_user(superuser, gone)
    client.force_login(superuser)

    html = client.get(reverse("admin:accounts_user_changelist") + "?deleted=yes").content.decode()

    assert "gone-member" in html
    assert "live-member" not in html
