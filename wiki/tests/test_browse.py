from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from accounts.models import Tier
from conftest import make_entry, make_entry_type, make_image, make_user
from wiki.models import Entry

pytestmark = pytest.mark.django_db

BROWSE_URL = reverse("home")


@pytest.fixture
def reader_client(client):
    client.force_login(make_user(tier=Tier.VIEWER))
    return client


def names(response):
    """The entry names on the results page, in order."""
    return [entry.name for entry in response.context["entries"]]


# --- Text search ---


def test_text_search_puts_name_matches_first(reader_client):
    # The name match is the oldest, so plain "recently edited" order would put it last.
    make_entry(name="Lantern Keeper", summary="Tends the harbor lights.")
    make_entry(name="Mira", summary="Carries a silver lantern.")
    make_entry(name="Old Docks", summary="A place.", infobox="Landmark: The Lantern Tower")
    make_entry(name="Kael", summary="A smuggler.", body="He once stole a LANTERN.")
    make_entry(name="Unrelated", summary="Nothing to see here.")

    response = reader_client.get(BROWSE_URL, {"q": "lantern"})

    found = names(response)
    assert found[0] == "Lantern Keeper"
    assert set(found[1:]) == {"Mira", "Old Docks", "Kael"}


# --- Username and role ---


@pytest.mark.parametrize(
    ("role", "expected"),
    [
        ("any", {"Posted", "Authored", "Created", "Posted and created"}),
        ("poster", {"Posted", "Posted and created"}),
        ("author", {"Authored"}),
        ("creator", {"Created", "Posted and created"}),
    ],
)
def test_username_search_matches_the_chosen_role(reader_client, role, expected):
    kael = make_user(tier=Tier.CONTRIBUTOR, username="Kael")
    make_entry(name="Posted", poster=kael)
    make_entry(name="Authored").authors.add(kael)
    make_entry(name="Created").creators.add(kael)
    make_entry(name="Posted and created", poster=kael).creators.add(kael)
    make_entry(name="Unrelated")

    response = reader_client.get(BROWSE_URL, {"user": "kael", "role": role})

    found = names(response)
    assert set(found) == expected
    assert len(found) == len(expected)  # Each entry once, even when it matches two roles.


# --- Pagination ---


def test_pagination_shows_20_per_page_and_keeps_the_filters(reader_client):
    dragons = make_entry_type(name="Dragon")
    for n in range(21):
        make_entry(name=f"Ember Wyrm {n}", entry_type=dragons)
    for n in range(5):
        make_entry(name=f"Unrelated {n}")
    params = {"q": "wyrm", "type": dragons.slug, "sort": "created"}

    first = reader_client.get(BROWSE_URL, params)

    assert len(names(first)) == 20
    content = first.content.decode()
    assert "?q=wyrm&amp;type=dragon&amp;sort=created&amp;page=2" in content
    second = reader_client.get(BROWSE_URL, {**params, "page": 2})
    assert names(second) == ["Ember Wyrm 20"]  # Oldest first, so the newest is last.


# --- Other filters, sorting and the page itself ---


def test_type_filter_shows_only_that_type(reader_client):
    places = make_entry_type(name="Place")
    make_entry(name="Old Docks", entry_type=places)
    make_entry(name="Kael")

    response = reader_client.get(BROWSE_URL, {"type": places.slug})

    assert names(response) == ["Old Docks"]


def test_an_unknown_type_is_ignored(reader_client):
    make_entry(name="Kael")

    response = reader_client.get(BROWSE_URL, {"type": "no-such-type"})

    assert names(response) == ["Kael"]


def test_filters_combine(reader_client):
    kael = make_user(tier=Tier.CONTRIBUTOR, username="Kael")
    places = make_entry_type(name="Place")
    make_entry(name="Kael's Hideout", entry_type=places, poster=kael)
    make_entry(name="Kael's Boat", poster=kael)  # Another type.
    make_entry(name="Hideout Ruins", entry_type=places)  # Another poster.

    response = reader_client.get(
        BROWSE_URL, {"q": "hideout", "type": places.slug, "user": "kael", "role": "poster"}
    )

    assert names(response) == ["Kael's Hideout"]


@pytest.mark.parametrize(
    ("sort", "expected"),
    [
        ("-edited", ["Edited recently", "Newest", "Oldest"]),
        ("edited", ["Oldest", "Newest", "Edited recently"]),
        ("-created", ["Newest", "Edited recently", "Oldest"]),
        ("created", ["Oldest", "Edited recently", "Newest"]),
    ],
)
def test_sort_orders(reader_client, sort, expected):
    now = timezone.now()
    for name, created_days_ago, edited_days_ago in [
        ("Oldest", 30, 30),
        ("Edited recently", 20, 1),
        ("Newest", 10, 10),
    ]:
        entry = make_entry(name=name)
        Entry.objects.filter(pk=entry.pk).update(
            created_at=now - timedelta(days=created_days_ago),
            updated_at=now - timedelta(days=edited_days_ago),
        )

    response = reader_client.get(BROWSE_URL, {"sort": sort})

    assert names(response) == expected


def test_deleted_entries_are_not_listed(reader_client):
    make_entry(name="Kael")
    make_entry(name="Gone").soft_delete(make_user(tier=Tier.MODERATOR))

    assert names(reader_client.get(BROWSE_URL)) == ["Kael"]


def test_htmx_requests_get_only_the_results(reader_client):
    make_entry(name="Kael")

    full = reader_client.get(BROWSE_URL)
    partial = reader_client.get(BROWSE_URL, headers={"HX-Request": "true"})
    restore = reader_client.get(
        BROWSE_URL, headers={"HX-Request": "true", "HX-History-Restore-Request": "true"}
    )

    assert b'id="results"' in full.content and b"<html" in full.content
    assert b"<html" not in partial.content and b"Kael" in partial.content
    assert b"<html" in restore.content  # The back button needs the whole page.


def test_cards_show_name_type_summary_and_a_placeholder(reader_client):
    make_entry(name="Kael", entry_type=make_entry_type(name="Smuggler"), summary="Owes everyone.")

    content = reader_client.get(BROWSE_URL).content.decode()

    assert "Kael" in content and "Smuggler" in content and "Owes everyone." in content
    assert "data-image-placeholder" in content  # No image and no type icon.


def test_card_images_load_lazily(reader_client):
    make_entry(name="Kael", image=make_image())

    content = reader_client.get(BROWSE_URL).content.decode()

    assert 'loading="lazy"' in content


def test_travelers_are_sent_to_the_pending_page(client):
    client.force_login(make_user(tier=Tier.PENDING))

    response = client.get(BROWSE_URL, {"q": "kael"})

    assert response.url == reverse("accounts:pending")
