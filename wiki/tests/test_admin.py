import pytest
from django.urls import reverse

from accounts.models import Tier
from conftest import make_entry, make_user
from wiki.models import Entry, EntryType

pytestmark = pytest.mark.django_db


@pytest.fixture
def admin_client(client):
    client.force_login(make_user(tier=Tier.MODERATOR, is_staff=True, is_superuser=True))
    return client


def test_admin_lists_entry_types_and_entries(admin_client):
    make_entry(name="Aria Vell")

    assert admin_client.get(reverse("admin:wiki_entrytype_changelist")).status_code == 200
    response = admin_client.get(reverse("admin:wiki_entry_changelist"))
    assert response.status_code == 200
    assert b"Aria Vell" in response.content


def test_creating_an_entry_in_admin_sets_the_poster(admin_client):
    superuser = admin_client.session["_auth_user_id"]
    character = EntryType.objects.get(slug="character")

    response = admin_client.post(
        reverse("admin:wiki_entry_add"),
        {
            "name": "Aria Vell",
            "entry_type": character.pk,
            "summary": "A cartographer.",
            "body": "",
            "infobox": "",
            "other_creators": "The community",
        },
    )

    assert response.status_code == 302
    entry = Entry.objects.get(name="Aria Vell")
    assert str(entry.poster.pk) == superuser


def test_creating_an_entry_type_in_admin_generates_its_slug(admin_client):
    response = admin_client.post(
        reverse("admin:wiki_entrytype_add"), {"name": "Faction", "suggested_labels": "Leader"}
    )

    assert response.status_code == 302
    assert EntryType.objects.get(name="Faction").slug == "faction"
