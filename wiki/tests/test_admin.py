import re

import pytest
from django.urls import reverse

from accounts.models import Tier
from conftest import make_entry, make_image, make_user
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


def test_permanently_deleting_an_entry_removes_only_image_files_nothing_else_uses(
    admin_client, django_capture_on_commit_callbacks
):
    poster = make_user(tier=Tier.CONTRIBUTOR)
    entry = make_entry(poster=poster, image=make_image("old.png"))
    entry.save_revision(editor=poster)  # Revision 1 uses old.png.
    old_file = entry.image.name
    entry.image = make_image("new.png")
    entry.save()
    entry.save_revision(editor=poster)  # Revision 2 uses new.png; old.png is kept.
    new_file = entry.image.name
    # Another entry still uses old.png, so it must survive.
    other = make_entry(name="Other", poster=poster)
    Entry.all_objects.filter(pk=other.pk).update(image=old_file)
    storage = entry.image.storage
    entry.soft_delete(poster)

    with django_capture_on_commit_callbacks(execute=True):
        response = admin_client.post(
            reverse("admin:wiki_entry_delete", args=[entry.pk]), {"post": "yes"}
        )

    assert response.status_code == 302
    assert not Entry.all_objects.filter(pk=entry.pk).exists()
    assert not storage.exists(new_file)  # Used only by the deleted entry.
    assert storage.exists(old_file)  # Still used by the other entry.


def test_restoring_a_revision_brings_back_its_content_as_a_new_revision(admin_client):
    poster = make_user(tier=Tier.CONTRIBUTOR)
    first_author = make_user(tier=Tier.CONTRIBUTOR)
    later_author = make_user(tier=Tier.CONTRIBUTOR)
    creator = make_user(tier=Tier.VIEWER)
    entry = make_entry(
        name="Aria Vell",
        poster=poster,
        body="The original body.",
        infobox="Species: Human",
        other_creators="The community",
        image=make_image("old.png"),
    )
    entry.creators.add(creator)
    entry.authors.add(first_author)
    first = entry.save_revision(editor=poster)
    old_image = entry.image.name

    # Vandalism: everything changed in revision 2.
    entry.name = "Defaced"
    entry.body = "Gone."
    entry.infobox = ""
    entry.other_creators = "Nobody"
    entry.image = make_image("new.png")
    entry.save()
    entry.creators.clear()
    entry.authors.set([later_author])
    entry.save_revision(editor=first_author)

    response = admin_client.post(
        reverse("admin:wiki_revision_changelist"),
        {"action": "restore_revision", "_selected_action": [first.pk], "index": 0},
    )

    assert response.status_code == 302
    entry.refresh_from_db()
    assert entry.name == "Aria Vell"
    assert entry.body == "The original body."
    assert entry.infobox == "Species: Human"
    assert entry.other_creators == "The community"
    assert entry.image.name == old_image
    assert list(entry.creators.all()) == [creator]
    assert list(entry.authors.all()) == [first_author]
    # The restore is itself recorded, as revision 3 by the superuser.
    newest = entry.revisions.first()
    assert newest.number == 3
    assert str(newest.editor.pk) == admin_client.session["_auth_user_id"]
    assert newest.name == "Aria Vell"
    assert list(newest.authors.all()) == [first_author]


def changelist_action(admin_client, model, action, objects, **extra):
    """Run an admin list action on the given objects, as the admin's own form does."""
    data = {"action": action, "_selected_action": [o.pk for o in objects], "index": 0}
    data.update(extra)
    return admin_client.post(reverse(f"admin:wiki_{model}_changelist"), data)


def test_the_restore_action_brings_back_deleted_entries(admin_client):
    entry = make_entry()
    entry.soft_delete(entry.poster)

    changelist_action(admin_client, "entry", "restore_entries", [entry])

    entry.refresh_from_db()
    assert entry.deleted_at is None
    assert entry.deleted_by is None
    assert Entry.objects.filter(pk=entry.pk).exists()


def test_the_deleted_filter_lists_only_deleted_entries(admin_client):
    make_entry(name="Still here")
    gone = make_entry(name="Long gone")
    gone.soft_delete(gone.poster)

    response = admin_client.get(reverse("admin:wiki_entry_changelist"), {"deleted": "yes"})

    assert b"Long gone" in response.content
    assert b"Still here" not in response.content


def test_a_live_entry_cannot_be_permanently_deleted(admin_client):
    entry = make_entry()

    response = admin_client.post(
        reverse("admin:wiki_entry_delete", args=[entry.pk]), {"post": "yes"}
    )

    assert response.status_code == 403
    assert Entry.objects.filter(pk=entry.pk).exists()


def test_the_bulk_permanent_delete_skips_live_entries(
    admin_client, django_capture_on_commit_callbacks
):
    live = make_entry(name="Live")
    gone = make_entry(name="Gone")
    gone.soft_delete(gone.poster)

    # Step 1: choosing the action shows Django's confirmation page for the deleted entry.
    confirmation = changelist_action(admin_client, "entry", "delete_selected", [live, gone])
    assert confirmation.status_code == 200
    assert b"Gone" in confirmation.content
    # Step 2: "Yes, I'm sure" posts back the action name the confirmation form holds.
    action = re.search(rb'name="action" value="([^"]+)"', confirmation.content)[1].decode()
    with django_capture_on_commit_callbacks(execute=True):
        response = changelist_action(admin_client, "entry", action, [gone], post="yes")

    assert response.status_code == 302
    assert Entry.objects.filter(pk=live.pk).exists()
    assert not Entry.all_objects.filter(pk=gone.pk).exists()


def test_restoring_needs_exactly_one_revision(admin_client):
    entry = make_entry()
    first = entry.save_revision(editor=entry.poster)
    second = entry.save_revision(editor=entry.poster)

    changelist_action(admin_client, "revision", "restore_revision", [first, second])

    assert entry.current_revision_number() == 2  # Nothing was restored.


def test_deleting_revisions_removes_image_files_nothing_else_uses(
    admin_client, django_capture_on_commit_callbacks
):
    entry = make_entry(image=make_image("bad.png"))
    bad = entry.save_revision(editor=entry.poster)
    bad_file = entry.image.name
    entry.image = make_image("good.png")
    entry.save()
    entry.save_revision(editor=entry.poster)
    storage = entry.image.storage

    # The entry still uses good.png, so deleting its revision keeps the file.
    with django_capture_on_commit_callbacks(execute=True):
        admin_client.post(
            reverse("admin:wiki_revision_delete", args=[entry.revisions.first().pk]),
            {"post": "yes"},
        )
    assert storage.exists(entry.image.name)

    # Nothing uses bad.png once its only revision is gone.
    with django_capture_on_commit_callbacks(execute=True):
        changelist_action(admin_client, "revision", "delete_selected", [bad], post="yes")
    assert not storage.exists(bad_file)
    assert entry.revisions.count() == 0
    entry.refresh_from_db()  # The entry itself is untouched.
    assert entry.image.name != bad_file


def test_revision_history_is_listed_on_the_entry_admin_page(admin_client):
    entry = make_entry()
    revision = entry.save_revision(editor=entry.poster)

    response = admin_client.get(reverse("admin:wiki_entry_change", args=[entry.pk]))

    assert reverse("admin:wiki_revision_change", args=[revision.pk]).encode() in response.content
