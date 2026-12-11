import pytest
from django.urls import reverse

from accounts.models import Tier
from conftest import make_entry, make_user
from wiki.models import EntryType

pytestmark = pytest.mark.django_db


def edit_url(entry):
    return reverse("wiki:entry_edit", args=[entry.pk])


def form_data(entry, **overrides):
    """The entry's current content as edit-form data, with some fields changed."""
    data = {
        "name": entry.name,
        "entry_type": entry.entry_type.pk,
        "summary": entry.summary,
        "body": entry.body,
        "infobox": entry.infobox,
        "creators": [c.pk for c in entry.creators.all()],
        "other_creators": entry.other_creators,
        "base_revision": entry.current_revision_number(),  # Up to date: no conflict.
    }
    data.update(overrides)
    return data


def test_saving_an_edit_writes_a_new_full_revision_including_the_authors(client):
    poster = make_user(tier=Tier.CONTRIBUTOR)
    author = make_user(tier=Tier.CONTRIBUTOR)
    creator = make_user(tier=Tier.VIEWER)
    entry = make_entry(poster=poster, other_creators="The community", body="Old body.")
    entry.authors.add(author)
    entry.save_revision(editor=poster)  # Revision 1, as if created in the app.
    location = EntryType.objects.get(slug="location")
    client.force_login(author)

    response = client.post(
        edit_url(entry),
        form_data(
            entry,
            name="Aria Vell (Shadow Realm)",
            entry_type=location.pk,
            summary="A cartographer of the Shadow Realm.",
            body="New body.",
            infobox="Species: Shade",
            creators=[creator.pk],
            other_creators="",
        ),
    )

    entry.refresh_from_db()
    assert response.status_code == 302
    assert response.url == entry.get_absolute_url()
    assert entry.poster == poster  # Editing never changes the poster.

    revision = entry.revisions.first()  # Newest first.
    assert revision.number == 2
    assert revision.editor == author
    assert revision.name == "Aria Vell (Shadow Realm)"
    assert revision.entry_type == location
    assert revision.summary == "A cartographer of the Shadow Realm."
    assert revision.body == "New body."
    assert revision.infobox == "Species: Shade"
    assert list(revision.creators.all()) == [creator]
    assert revision.other_creators == ""
    assert list(revision.authors.all()) == [author]
    assert entry.updated_at == revision.created_at


# --- Access ---


@pytest.mark.parametrize("tier", [Tier.VIEWER, Tier.CONTRIBUTOR])
def test_unrelated_reader_or_scribe_gets_403_and_nothing_changes(client, tier):
    entry = make_entry(body="Original.")
    client.force_login(make_user(tier=tier))

    assert client.get(edit_url(entry)).status_code == 403
    response = client.post(edit_url(entry), form_data(entry, body="Vandalism."))

    assert response.status_code == 403
    entry.refresh_from_db()
    assert entry.body == "Original."
    assert entry.revisions.count() == 0


def test_demoted_poster_gets_403(client):
    poster = make_user(tier=Tier.VIEWER)  # A Scribe who was demoted to Reader.
    entry = make_entry(poster=poster)
    client.force_login(poster)

    assert client.get(edit_url(entry)).status_code == 403


def test_traveler_is_sent_to_the_pending_page(client):
    client.force_login(make_user(tier=Tier.PENDING))

    response = client.get(edit_url(make_entry()))

    assert response.url == reverse("accounts:pending")


@pytest.mark.parametrize("who", ["poster", "author", "archivist"])
def test_poster_author_and_archivist_can_edit(client, who):
    entry = make_entry(other_creators="The community")
    user = {
        "poster": entry.poster,
        "author": make_user(tier=Tier.CONTRIBUTOR),
        "archivist": make_user(tier=Tier.MODERATOR),
    }[who]
    if who == "author":
        entry.authors.add(user)
    client.force_login(user)

    page = client.get(edit_url(entry))
    response = client.post(edit_url(entry), form_data(entry, body="Retconned."), follow=True)

    assert page.status_code == 200
    assert f"Edit {entry.name}" in page.content.decode()
    entry.refresh_from_db()
    assert entry.body == "Retconned."
    assert "Entry saved." in response.content.decode()


def test_editing_a_soft_deleted_entry_is_a_404(client):
    from django.utils import timezone

    entry = make_entry(deleted_at=timezone.now())
    client.force_login(make_user(tier=Tier.MODERATOR))

    assert client.get(edit_url(entry)).status_code == 404


def test_editing_keeps_the_authors_and_refuses_an_entry_without_creators(client):
    entry = make_entry(other_creators="The community")
    author = make_user(tier=Tier.CONTRIBUTOR)
    entry.authors.add(author)
    client.force_login(entry.poster)

    client.post(edit_url(entry), form_data(entry, body="Changed."))
    assert list(entry.authors.all()) == [author]

    response = client.post(edit_url(entry), form_data(entry, other_creators="", body="Draft."))
    assert response.status_code == 200
    assert "Give at least one creator" in response.content.decode()
    assert "Draft." in response.content.decode()  # The user's text is kept.
    assert entry.revisions.count() == 1
