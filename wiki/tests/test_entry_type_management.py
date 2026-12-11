import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse

from accounts.models import Tier
from conftest import make_entry, make_entry_type, make_image, make_user
from wiki.models import EntryType

pytestmark = pytest.mark.django_db

LIST_URL = reverse("wiki:entry_type_list")
CREATE_URL = reverse("wiki:entry_type_create")


def edit_url(entry_type):
    return reverse("wiki:entry_type_edit", args=[entry_type.slug])


def delete_url(entry_type):
    return reverse("wiki:entry_type_delete", args=[entry_type.slug])


@pytest.fixture
def archivist_client(client):
    client.force_login(make_user(tier=Tier.MODERATOR))
    return client


# --- Access --------------------------------------------------------------------------


def all_type_urls():
    entry_type = make_entry_type(name="Faction")
    return [LIST_URL, CREATE_URL, edit_url(entry_type), delete_url(entry_type)]


@pytest.mark.parametrize("tier", [Tier.VIEWER, Tier.CONTRIBUTOR])
def test_readers_and_scribes_get_a_403_on_every_type_page(client, tier):
    client.force_login(make_user(tier=tier))

    for url in all_type_urls():
        response = client.get(url)
        assert response.status_code == 403
        assert b"Archivist" in response.content  # The 403 page names the tier needed.


def test_travelers_are_sent_to_the_pending_page(client):
    client.force_login(make_user(tier=Tier.PENDING))

    response = client.get(LIST_URL)

    assert response.url == reverse("accounts:pending")


def test_scribes_cannot_add_a_type_by_posting(client):
    client.force_login(make_user(tier=Tier.CONTRIBUTOR))

    client.post(CREATE_URL, {"name": "Faction"})

    assert not EntryType.objects.filter(name="Faction").exists()


@pytest.mark.parametrize("is_superuser", [False, True])
def test_archivists_and_the_superuser_see_the_list(client, is_superuser):
    user = make_user(tier=Tier.MODERATOR if not is_superuser else Tier.PENDING)
    user.is_superuser = is_superuser
    user.save()
    client.force_login(user)

    response = client.get(LIST_URL)

    assert response.status_code == 200
    assert b"Character" in response.content


def test_the_navbar_links_archivists_to_the_type_page(archivist_client):
    response = archivist_client.get(reverse("home"))

    assert LIST_URL.encode() in response.content


def test_the_navbar_hides_the_link_from_scribes(client):
    client.force_login(make_user(tier=Tier.CONTRIBUTOR))

    response = client.get(reverse("home"))

    assert LIST_URL.encode() not in response.content


# --- Adding ----------------------------------------------------------------------------


def test_an_archivist_adds_a_type_with_labels_and_an_icon(archivist_client):
    response = archivist_client.post(
        CREATE_URL,
        {"name": "Faction", "suggested_labels": "Leader\nBase", "icon": make_image()},
    )

    assert response.url == LIST_URL
    faction = EntryType.objects.get(name="Faction")
    assert faction.slug == "faction"
    assert faction.suggested_labels.splitlines() == ["Leader", "Base"]
    assert faction.icon
    toasts = [str(m) for m in archivist_client.get(LIST_URL).context["messages"]]
    assert 'Entry type "Faction" added.' in toasts


def test_a_new_type_appears_in_the_create_form_and_the_type_filter(archivist_client):
    archivist_client.post(CREATE_URL, {"name": "Faction"})

    create_page = archivist_client.get(reverse("wiki:entry_create"))
    browse_page = archivist_client.get(reverse("home"))

    faction = EntryType.objects.get(name="Faction")
    assert faction in create_page.context["form"].fields["entry_type"].queryset
    assert b'value="faction"' in browse_page.content


def test_a_name_already_used_in_any_case_is_refused(archivist_client):
    response = archivist_client.post(CREATE_URL, {"name": "character"})

    assert response.status_code == 200
    assert "name" in response.context["form"].errors
    assert EntryType.objects.filter(name__iexact="character").count() == 1


def test_a_type_without_a_name_is_refused(archivist_client):
    response = archivist_client.post(CREATE_URL, {"name": ""})

    assert response.status_code == 200
    assert "name" in response.context["form"].errors


def test_an_icon_that_is_not_an_image_is_refused(archivist_client):
    fake = SimpleUploadedFile("icon.png", b"not really an image")

    response = archivist_client.post(CREATE_URL, {"name": "Faction", "icon": fake})

    assert "icon" in response.context["form"].errors
    assert not EntryType.objects.filter(name="Faction").exists()


# --- Editing ---------------------------------------------------------------------------


def test_renaming_keeps_the_slug_and_existing_urls(archivist_client):
    entry_type = make_entry_type(name="Faction")
    make_entry(name="The Ashen Hand", entry_type=entry_type)
    old_filter_url = reverse("home") + "?type=faction"

    response = archivist_client.post(
        edit_url(entry_type), {"name": "Guild", "suggested_labels": "Leader"}
    )

    assert response.url == LIST_URL
    entry_type.refresh_from_db()
    assert entry_type.name == "Guild"
    assert entry_type.slug == "faction"
    assert archivist_client.get(edit_url(entry_type)).status_code == 200
    assert b"The Ashen Hand" in archivist_client.get(old_filter_url).content


def test_keeping_the_same_name_is_not_a_duplicate(archivist_client):
    entry_type = make_entry_type(name="Faction")

    response = archivist_client.post(
        edit_url(entry_type), {"name": "Faction", "suggested_labels": "Leader\nMotto"}
    )

    assert response.status_code == 302
    entry_type.refresh_from_db()
    assert entry_type.suggested_labels.splitlines() == ["Leader", "Motto"]


def test_an_unknown_type_slug_gives_a_404(archivist_client):
    response = archivist_client.get(reverse("wiki:entry_type_edit", args=["no-such-type"]))

    assert response.status_code == 404


# --- Deleting --------------------------------------------------------------------------


def test_an_unused_type_can_be_deleted(archivist_client):
    entry_type = make_entry_type(name="Faction")

    response = archivist_client.post(delete_url(entry_type))

    assert response.url == LIST_URL
    assert not EntryType.objects.filter(pk=entry_type.pk).exists()


def test_the_confirmation_page_does_not_delete(archivist_client):
    entry_type = make_entry_type(name="Faction")

    response = archivist_client.get(delete_url(entry_type))

    assert b"Delete type" in response.content
    assert EntryType.objects.filter(pk=entry_type.pk).exists()


def test_a_type_in_use_is_not_deleted_and_the_user_is_told_why(archivist_client):
    entry_type = make_entry_type(name="Faction")
    make_entry(entry_type=entry_type)

    response = archivist_client.post(delete_url(entry_type), follow=True)

    assert EntryType.objects.filter(pk=entry_type.pk).exists()
    toasts = [str(m) for m in response.context["messages"]]
    assert any("can't be deleted because 1 entry uses it" in t for t in toasts)


def test_a_type_used_only_by_deleted_entries_is_still_protected(archivist_client):
    entry_type = make_entry_type(name="Faction")
    entry = make_entry(entry_type=entry_type)
    entry.soft_delete(entry.poster)

    response = archivist_client.post(delete_url(entry_type), follow=True)

    assert EntryType.objects.filter(pk=entry_type.pk).exists()
    toasts = [str(m) for m in response.context["messages"]]
    assert any("1 of them deleted" in t for t in toasts)


def test_the_confirmation_page_explains_a_type_in_use_and_hides_the_button(archivist_client):
    entry_type = make_entry_type(name="Faction")
    make_entry(entry_type=entry_type)

    response = archivist_client.get(delete_url(entry_type))

    assert b"can&#x27;t be deleted" in response.content
    assert b"Delete type" not in response.content
