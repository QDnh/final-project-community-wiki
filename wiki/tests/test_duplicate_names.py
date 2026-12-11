import pytest
from django.contrib.messages import get_messages
from django.urls import reverse

from accounts.models import Tier
from conftest import make_entry, make_user
from wiki.models import Entry, EntryType

pytestmark = pytest.mark.django_db


def test_a_same_name_entry_is_saved_with_a_warning_naming_the_other(client):
    character = EntryType.objects.get(slug="character")
    make_entry(name="Aria Vell", entry_type=character, poster=make_user(username="sue"))
    client.force_login(make_user(tier=Tier.CONTRIBUTOR))

    response = client.post(
        reverse("wiki:entry_create"),
        {
            "name": "aria vell",  # Capitals don't matter.
            "entry_type": EntryType.objects.get(slug="location").pk,
            "summary": "A ruined lighthouse.",
            "other_creators": "The community",
        },
    )

    assert response.status_code == 302  # Saved: the warning never blocks.
    assert Entry.objects.filter(name__iexact="aria vell").count() == 2
    warnings = [m.message for m in get_messages(response.wsgi_request) if m.level_tag == "warning"]
    assert len(warnings) == 1
    assert "Character" in warnings[0] and "sue" in warnings[0]


def test_editing_a_variant_without_renaming_it_gives_no_warning(client):
    from wiki.tests.test_entry_edit import edit_url, form_data

    make_entry(name="Aria Vell")
    variant = make_entry(name="Aria Vell", other_creators="The community")
    client.force_login(variant.poster)

    response = client.post(edit_url(variant), form_data(variant, body="Edited."))

    assert response.status_code == 302
    assert not [m for m in get_messages(response.wsgi_request) if m.level_tag == "warning"]
