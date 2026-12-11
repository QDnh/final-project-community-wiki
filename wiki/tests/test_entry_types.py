import pytest
from django.db.models import ProtectedError

from conftest import make_entry, make_entry_type
from wiki.models import EntryType

pytestmark = pytest.mark.django_db


def test_fresh_database_has_the_starting_types():
    names = set(EntryType.objects.values_list("name", flat=True))

    assert {"Character", "Location", "Item", "Ability"} <= names


def test_starting_types_have_suggested_labels():
    character = EntryType.objects.get(slug="character")

    assert "Species" in character.suggested_labels.splitlines()


def test_slug_is_generated_from_the_name():
    assert make_entry_type(name="Secret Faction").slug == "secret-faction"


def test_slug_stays_fixed_when_the_type_is_renamed():
    entry_type = make_entry_type(name="Faction")

    entry_type.name = "Guild"
    entry_type.save()
    entry_type.refresh_from_db()

    assert entry_type.slug == "faction"


def test_slug_is_unique_even_when_a_renamed_type_freed_the_name():
    first = make_entry_type(name="Event")
    first.name = "Happening"
    first.save()

    second = make_entry_type(name="Event")

    assert second.slug == "event-2"


def test_type_with_entries_cannot_be_deleted():
    entry = make_entry()

    with pytest.raises(ProtectedError):
        entry.entry_type.delete()
