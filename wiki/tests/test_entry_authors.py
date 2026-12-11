import pytest
from django.urls import reverse

from accounts.models import Tier
from conftest import make_entry, make_user

pytestmark = pytest.mark.django_db


def test_author_picker_offers_only_active_scribes_and_above_who_are_not_already_on_the_entry(
    client,
):
    poster = make_user(tier=Tier.CONTRIBUTOR, username="scr-poster")
    entry = make_entry(poster=poster)
    existing_author = make_user(tier=Tier.CONTRIBUTOR, username="scr-author")
    entry.authors.add(existing_author)
    scribe = make_user(tier=Tier.CONTRIBUTOR, username="scr-scribe")
    archivist = make_user(tier=Tier.MODERATOR, username="scr-archivist")
    make_user(tier=Tier.VIEWER, username="scr-reader")
    make_user(tier=Tier.PENDING, username="scr-traveler")
    make_user(tier=Tier.CONTRIBUTOR, username="scr-deleted", is_active=False)
    reader = make_user(tier=Tier.VIEWER, username="scr-reader-2")
    client.force_login(poster)

    response = client.get(
        reverse("wiki:entry_author_search", args=[entry.pk]),
        {"q": "SCR"},  # Case-insensitive match on part of the username.
        HTTP_HX_REQUEST="true",
    )

    offered = {member.username for member in response.context["candidates"]}
    assert offered == {"scr-scribe", "scr-archivist"}
    assert scribe.username in response.content.decode()
    assert archivist.username in response.content.decode()

    # Posting an ineligible member directly is refused too.
    client.post(
        reverse("wiki:entry_authors", args=[entry.pk]),
        {"action": "add", "user": reader.pk},
        HTTP_HX_REQUEST="true",
    )
    assert set(entry.authors.all()) == {existing_author}


def authors_url(entry):
    return reverse("wiki:entry_authors", args=[entry.pk])


def search_url(entry):
    return reverse("wiki:entry_author_search", args=[entry.pk])


# --- Who may manage authors ---


@pytest.mark.parametrize("who", ["author", "unrelated scribe", "reader"])
def test_only_the_poster_or_an_archivist_can_use_the_author_pages(client, who):
    entry = make_entry()
    scribe = make_user(tier=Tier.CONTRIBUTOR)
    user = make_user(tier=Tier.VIEWER if who == "reader" else Tier.CONTRIBUTOR)
    if who == "author":
        entry.authors.add(user)
    client.force_login(user)

    assert client.get(authors_url(entry)).status_code == 403
    assert client.get(search_url(entry), {"q": "user"}).status_code == 403
    response = client.post(authors_url(entry), {"action": "add", "user": scribe.pk})
    assert response.status_code == 403
    assert scribe not in entry.authors.all()


def test_archivist_can_manage_any_entrys_authors(client):
    entry = make_entry()
    scribe = make_user(tier=Tier.CONTRIBUTOR)
    client.force_login(make_user(tier=Tier.MODERATOR))

    assert client.get(authors_url(entry)).status_code == 200
    client.post(authors_url(entry), {"action": "add", "user": scribe.pk})

    assert list(entry.authors.all()) == [scribe]


# --- Adding and removing ---


def test_adding_and_removing_authors_each_write_a_revision(client):
    entry = make_entry(other_creators="The community")
    entry.save_revision(editor=entry.poster)
    scribe = make_user(tier=Tier.CONTRIBUTOR, username="helper")
    client.force_login(entry.poster)

    response = client.post(
        authors_url(entry), {"action": "add", "user": scribe.pk}, HTTP_HX_REQUEST="true"
    )

    content = response.content.decode()
    assert 'id="authors-list"' in content  # Just the partial, for HTMX.
    assert "<html" not in content
    assert "helper added as an author." in content  # The toast, out of band.
    revision = entry.revisions.first()
    assert (revision.number, revision.editor) == (2, entry.poster)
    assert list(revision.authors.all()) == [scribe]

    client.post(authors_url(entry), {"action": "remove", "user": scribe.pk})

    assert list(entry.authors.all()) == []
    revision = entry.revisions.first()
    assert revision.number == 3
    assert list(revision.authors.all()) == []


def test_removing_someone_who_is_not_an_author_changes_nothing(client):
    entry = make_entry()
    client.force_login(entry.poster)

    client.post(authors_url(entry), {"action": "remove", "user": entry.poster.pk})

    assert entry.revisions.count() == 0


def test_non_htmx_post_redirects_back_to_the_authors_page(client):
    entry = make_entry()
    client.force_login(entry.poster)

    response = client.post(
        authors_url(entry), {"action": "add", "user": make_user(tier=Tier.CONTRIBUTOR).pk}
    )

    assert response.status_code == 302
    assert response.url == authors_url(entry)


def test_demoted_author_stays_listed_but_is_marked_without_edit_rights(client):
    entry = make_entry()
    demoted = make_user(tier=Tier.VIEWER, username="demoted-author")
    entry.authors.add(demoted)
    client.force_login(entry.poster)

    content = client.get(authors_url(entry)).content.decode()

    assert "demoted-author" in content
    assert "no edit rights" in content


def test_empty_search_offers_nobody(client):
    entry = make_entry()
    make_user(tier=Tier.CONTRIBUTOR)
    client.force_login(entry.poster)

    response = client.get(search_url(entry), {"q": "  "})

    assert list(response.context["candidates"]) == []
