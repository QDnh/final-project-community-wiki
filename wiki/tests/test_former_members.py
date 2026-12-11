"""Entries whose poster, authors, creators or editors have had their accounts deleted."""

import pytest
from django.urls import reverse

from accounts.models import Tier
from accounts.services import delete_user
from conftest import make_entry, make_user
from wiki.forms import EntryForm

pytestmark = pytest.mark.django_db

MARK = "(former member)"


@pytest.fixture
def archivist():
    return make_user(tier=Tier.MODERATOR)


@pytest.fixture
def gone(archivist):
    """A Scribe whose account the archivist has deleted."""
    scribe = make_user(tier=Tier.CONTRIBUTOR, username="gone-scribe")
    delete_user(archivist, scribe)
    scribe.refresh_from_db()
    return scribe


def test_a_deleted_member_is_marked_everywhere_on_the_entry_page(client, archivist, gone):
    entry = make_entry(poster=gone)
    entry.creators.add(gone)
    entry.save_revision(editor=gone)
    entry.save_revision(editor=gone)  # Revision 2 shows in the "Edited" list.
    client.force_login(make_user(tier=Tier.VIEWER))

    html = client.get(entry.get_absolute_url()).content.decode()

    # The creator row, the edit history and the authors column (as poster).
    assert html.count("gone-scribe <span") == 3
    assert html.count(MARK) == 3


def test_a_deleted_author_is_marked_in_the_footer(client, archivist, gone):
    entry = make_entry(other_creators="The community")
    entry.authors.add(gone)
    client.force_login(make_user(tier=Tier.VIEWER))

    html = client.get(entry.get_absolute_url()).content.decode()

    assert html.count(MARK) == 1


def test_active_members_are_not_marked(client):
    entry = make_entry(other_creators="The community")
    client.force_login(make_user(tier=Tier.VIEWER))

    assert MARK not in client.get(entry.get_absolute_url()).content.decode()


@pytest.mark.parametrize("role", ["any", "poster", "author", "creator"])
def test_username_search_still_finds_a_deleted_members_entries(client, archivist, gone, role):
    posted = make_entry(name="Posted", poster=gone)
    authored = make_entry(name="Authored")
    authored.authors.add(gone)
    created = make_entry(name="Created")
    created.creators.add(gone)
    expected = {"any": {posted, authored, created}, "poster": {posted}}
    expected |= {"author": {authored}, "creator": {created}}
    client.force_login(make_user(tier=Tier.VIEWER))

    response = client.get(reverse("home"), {"user": "gone-scribe", "role": role})

    assert set(response.context["entries"]) == expected[role]


@pytest.mark.parametrize("who", ["author", "archivist"])
def test_a_deleted_posters_entry_stays_editable(client, archivist, gone, who):
    entry = make_entry(poster=gone, other_creators="The community")
    author = make_user(tier=Tier.CONTRIBUTOR)
    entry.authors.add(author)
    client.force_login(author if who == "author" else archivist)

    response = client.post(
        reverse("wiki:entry_edit", args=[entry.pk]),
        {
            "name": entry.name,
            "entry_type": entry.entry_type.pk,
            "summary": entry.summary,
            "body": "Still maintained.",
            "infobox": "",
            "other_creators": entry.other_creators,
            "base_revision": 0,
        },
    )

    assert response.status_code == 302
    entry.refresh_from_db()
    assert entry.body == "Still maintained."


def test_deleted_members_are_left_out_of_the_pickers(archivist, gone):
    entry = make_entry()

    assert gone not in EntryForm().fields["creators"].queryset
    assert gone not in entry.author_candidates()


def test_editing_keeps_a_deleted_members_creator_credit(client, archivist, gone):
    entry = make_entry()
    entry.creators.add(gone)
    client.force_login(archivist)

    form = client.get(reverse("wiki:entry_edit", args=[entry.pk])).context["form"]
    client.post(
        reverse("wiki:entry_edit", args=[entry.pk]),
        {
            "name": entry.name,
            "entry_type": entry.entry_type.pk,
            "summary": entry.summary,
            "body": "Edited.",
            "infobox": "",
            "creators": [gone.pk],
            "other_creators": "",
            "base_revision": 0,
        },
    )

    assert f"gone-scribe {MARK}" in str(form["creators"])
    entry.refresh_from_db()
    assert entry.body == "Edited."
    assert list(entry.creators.all()) == [gone]
