import pytest
from django.urls import reverse

from accounts.models import Tier
from conftest import make_entry, make_user
from wiki.models import Entry

pytestmark = pytest.mark.django_db


def delete_url(entry):
    return reverse("wiki:entry_delete", args=[entry.pk])


def test_the_poster_soft_deletes_an_entry_and_it_disappears(client):
    poster = make_user(tier=Tier.CONTRIBUTOR)
    entry = make_entry(poster=poster)
    page_url = entry.get_absolute_url()
    client.force_login(poster)

    response = client.post(delete_url(entry))

    assert response.status_code == 302
    assert response.url == reverse("home")
    # Hidden, not erased: the record stays, with who deleted it and when.
    assert not Entry.objects.filter(pk=entry.pk).exists()
    deleted = Entry.all_objects.get(pk=entry.pk)
    assert deleted.deleted_at is not None
    assert deleted.deleted_by == poster
    assert client.get(page_url).status_code == 404


def test_the_confirmation_page_asks_before_deleting(client):
    poster = make_user(tier=Tier.CONTRIBUTOR)
    entry = make_entry(poster=poster)
    client.force_login(poster)

    response = client.get(delete_url(entry))

    assert response.status_code == 200
    assert b"Delete entry" in response.content
    assert Entry.objects.filter(pk=entry.pk).exists()  # Nothing happens until POST.


def test_an_archivist_can_delete_any_entry(client):
    archivist = make_user(tier=Tier.MODERATOR)
    entry = make_entry()
    client.force_login(archivist)

    client.post(delete_url(entry))

    assert Entry.all_objects.get(pk=entry.pk).deleted_by == archivist


@pytest.mark.parametrize("relation", ["author", "unrelated"])
def test_scribes_who_are_not_the_poster_get_a_403(client, relation):
    scribe = make_user(tier=Tier.CONTRIBUTOR)
    entry = make_entry()
    if relation == "author":
        entry.authors.add(scribe)
    client.force_login(scribe)

    assert client.get(delete_url(entry)).status_code == 403
    assert client.post(delete_url(entry)).status_code == 403
    assert Entry.objects.filter(pk=entry.pk).exists()


def test_a_poster_demoted_below_scribe_cannot_delete(client):
    poster = make_user(tier=Tier.CONTRIBUTOR)
    entry = make_entry(poster=poster)
    poster.tier = Tier.VIEWER
    poster.save()
    client.force_login(poster)

    assert client.post(delete_url(entry)).status_code == 403
    assert Entry.objects.filter(pk=entry.pk).exists()


def test_the_delete_button_shows_only_to_those_who_can_delete(client):
    poster = make_user(tier=Tier.CONTRIBUTOR)
    author = make_user(tier=Tier.CONTRIBUTOR)
    entry = make_entry(poster=poster)
    entry.authors.add(author)
    button = delete_url(entry).encode()

    client.force_login(poster)
    assert button in client.get(entry.get_absolute_url()).content
    client.force_login(author)
    assert button not in client.get(entry.get_absolute_url()).content


def test_a_deleted_entry_is_gone_from_every_page(client):
    archivist = make_user(tier=Tier.MODERATOR)
    entry = make_entry()
    entry.soft_delete(archivist)
    client.force_login(archivist)

    for url in [
        reverse("wiki:entry_redirect", args=[entry.pk]),
        entry.get_absolute_url(),
        reverse("wiki:entry_edit", args=[entry.pk]),
        reverse("wiki:entry_authors", args=[entry.pk]),
        delete_url(entry),
    ]:
        assert client.get(url).status_code == 404, url
