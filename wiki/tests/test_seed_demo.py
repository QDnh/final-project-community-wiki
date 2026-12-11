import pytest
from django.core.management import CommandError, call_command
from django.db.models import Count

from accounts.models import AccountAuditLog, Tier, User
from wiki.management.commands.seed_demo import DEMO_PASSWORD
from wiki.models import Entry, EntryType, Revision

pytestmark = pytest.mark.django_db


def test_refuses_to_run_with_debug_off_and_changes_nothing(settings):
    settings.DEBUG = False

    with pytest.raises(CommandError, match="DEBUG"):
        call_command("seed_demo")

    assert not User.objects.exists()
    assert not Entry.all_objects.exists()


def test_creates_one_demo_account_per_tier_with_the_known_password(settings, client):
    settings.DEBUG = True

    call_command("seed_demo")

    for tier in Tier:
        assert User.objects.filter(tier=tier, is_active=True).exists()
    assert client.login(username="scribe@example.com", password=DEMO_PASSWORD)


def test_creates_sample_entries_with_variants_authors_creators_and_revisions(settings):
    settings.DEBUG = True

    call_command("seed_demo")

    entries = Entry.objects.all()
    assert entries.count() >= 15
    # Same-name variants exist.
    assert entries.values("name").annotate(n=Count("pk")).filter(n__gt=1).exists()
    assert entries.filter(authors__isnull=False).exists()
    assert entries.filter(creators__isnull=False).exists()
    assert entries.exclude(other_creators="").exists()
    assert not entries.filter(infobox="").exists()
    # Every entry has several revisions, numbered from 1.
    for entry in entries:
        numbers = list(entry.revisions.values_list("number", flat=True))
        assert len(numbers) >= 2
        assert sorted(numbers) == list(range(1, len(numbers) + 1))
    # Links in bodies point at real entry pages.
    linked = Entry.objects.get(name="Hollowmere")
    aria = Entry.objects.filter(name="Aria Vell").order_by("pk").first()
    assert aria.get_absolute_url() in linked.body


def test_creates_a_former_member_and_a_deleted_entry_for_the_recovery_demos(settings):
    settings.DEBUG = True

    call_command("seed_demo")

    former = User.objects.get(is_active=False)
    assert former.deleted_at is not None
    assert former.posted_entries.exists()
    assert AccountAuditLog.objects.filter(
        action=AccountAuditLog.Action.DELETED, target=former
    ).exists()
    assert Entry.all_objects.filter(deleted_at__isnull=False).exists()


def test_entries_are_dated_over_time_with_the_last_edit_as_updated_at(settings):
    settings.DEBUG = True

    call_command("seed_demo")

    entry = Entry.objects.get(name="Hollowmere")
    newest = entry.revisions.order_by("-number").first()
    oldest = entry.revisions.get(number=1)
    assert oldest.created_at == entry.created_at
    assert newest.created_at == entry.updated_at
    assert entry.updated_at > entry.created_at
    assert Revision.objects.values("created_at").distinct().count() > 1


def test_refuses_to_run_twice(settings):
    settings.DEBUG = True
    call_command("seed_demo")
    users, entries = User.objects.count(), Entry.all_objects.count()

    with pytest.raises(CommandError, match="already exists"):
        call_command("seed_demo")

    assert User.objects.count() == users
    assert Entry.all_objects.count() == entries


def test_puts_back_the_starting_types_after_a_flush(settings):
    settings.DEBUG = True
    EntryType.objects.all().delete()  # What `manage.py flush` leaves behind.

    call_command("seed_demo")

    assert set(EntryType.objects.values_list("slug", flat=True)) >= {
        "character",
        "location",
        "item",
        "ability",
    }
    assert Entry.objects.filter(entry_type__slug="character").exists()
