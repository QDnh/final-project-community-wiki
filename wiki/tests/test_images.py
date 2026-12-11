import pytest
from django.core.files.storage import default_storage
from django.core.files.uploadedfile import SimpleUploadedFile
from django.template.defaultfilters import filesizeformat
from django.urls import reverse

from accounts.models import Tier
from conftest import make_entry, make_entry_type, make_image, make_user
from wiki.models import Entry, EntryType

pytestmark = pytest.mark.django_db

CREATE_URL = reverse("wiki:entry_create")


def post_entry(client, image, name="Aria Vell"):
    """Post the create form with valid fields and the given image file."""
    return client.post(
        CREATE_URL,
        {
            "name": name,
            "entry_type": EntryType.objects.get(slug="character").pk,
            "summary": "A disgraced court cartographer.",
            "other_creators": "The community",
            "image": image,
        },
    )


# --- Only real JPG, PNG, WebP and GIF images ---


@pytest.mark.parametrize(
    "upload",
    [
        SimpleUploadedFile("fake.png", b"this is just text, not a picture"),
        make_image("sneaky.png", image_format="BMP"),
    ],
    ids=["not-an-image", "bmp-renamed-to-png"],
)
def test_files_that_are_not_real_allowed_images_are_refused(client, upload):
    client.force_login(make_user(tier=Tier.CONTRIBUTOR))

    response = post_entry(client, upload)

    assert response.status_code == 200
    assert not Entry.objects.exists()
    errors = response.context["form"].errors["image"]
    assert any("JPG, PNG, WebP or GIF" in error for error in errors)


@pytest.mark.parametrize(
    ("name", "image_format"),
    [("a.jpg", "JPEG"), ("a.png", "PNG"), ("a.webp", "WEBP"), ("a.gif", "GIF")],
)
def test_real_jpg_png_webp_and_gif_images_are_accepted(client, name, image_format):
    client.force_login(make_user(tier=Tier.CONTRIBUTOR))

    response = post_entry(client, make_image(name, image_format=image_format))

    assert response.status_code == 302
    assert Entry.objects.get().image.name.endswith(name.rsplit(".")[-1])


# --- Size limit (a setting, default 2 MB) ---


def test_images_over_the_size_limit_are_refused_with_the_limit_named(client, settings):
    image = make_image()
    settings.MAX_IMAGE_SIZE = image.size - 1
    client.force_login(make_user(tier=Tier.CONTRIBUTOR))

    response = post_entry(client, image)

    assert response.status_code == 200
    assert not Entry.objects.exists()
    errors = response.context["form"].errors["image"]
    assert any("too large" in error and filesizeformat(image.size - 1) in error for error in errors)


def test_images_exactly_at_the_size_limit_are_accepted(client, settings):
    image = make_image()
    settings.MAX_IMAGE_SIZE = image.size
    client.force_login(make_user(tier=Tier.CONTRIBUTOR))

    response = post_entry(client, image)

    assert response.status_code == 302
    assert Entry.objects.get().image


def test_the_default_size_limit_is_2_mb():
    from django.conf import settings

    assert settings.MAX_IMAGE_SIZE == 2 * 1024 * 1024


# --- Replacing an image keeps the old file for older revisions ---


def test_replacing_an_image_keeps_the_old_file_and_the_older_revision_still_points_to_it(client):
    client.force_login(make_user(tier=Tier.CONTRIBUTOR))
    post_entry(client, make_image("portrait.png"))
    entry = Entry.objects.get()
    old_name = entry.image.name

    # The superuser replaces the image with a new file of the same name.
    client.force_login(make_user(tier=Tier.MODERATOR, is_staff=True, is_superuser=True))
    response = client.post(
        reverse("admin:wiki_entry_change", args=[entry.pk]),
        {
            "name": entry.name,
            "entry_type": entry.entry_type.pk,
            "summary": entry.summary,
            "body": "",
            "infobox": "",
            "other_creators": "The community",
            "image": make_image("portrait.png", size=(16, 16)),
        },
    )

    assert response.status_code == 302
    entry.refresh_from_db()
    new_name = entry.image.name
    assert new_name != old_name
    assert default_storage.exists(old_name)
    assert default_storage.exists(new_name)
    first, second = entry.revisions.order_by("number")
    assert first.image.name == old_name
    assert second.image.name == new_name


def test_the_edit_form_shows_the_current_image_with_a_remove_checkbox_that_clears_it(client):
    poster = make_user(tier=Tier.CONTRIBUTOR)
    client.force_login(poster)
    post_entry(client, make_image("portrait.png"))
    entry = Entry.objects.get()
    old_name = entry.image.name
    edit_url = reverse("wiki:entry_edit", args=[entry.pk])

    content = client.get(edit_url).content.decode()

    # The checkbox and its label are kept together, inside one label element.
    assert 'name="image-clear"' in content
    label_start = content.index('for="image-clear_id"')
    assert content.index('name="image-clear"') > label_start
    assert content.index("Remove image") > content.index('name="image-clear"')

    response = client.post(
        edit_url,
        {
            "name": entry.name,
            "entry_type": entry.entry_type.pk,
            "summary": entry.summary,
            "other_creators": "The community",
            "base_revision": 1,
            "image-clear": "on",
        },
    )

    assert response.status_code == 302
    entry.refresh_from_db()
    assert not entry.image
    assert default_storage.exists(old_name)  # Kept, because revision 1 still uses it.


# --- What the entry page shows in the sidebar ---


def view_entry(client, entry):
    client.force_login(make_user(tier=Tier.VIEWER))
    return client.get(entry.get_absolute_url())


def test_an_entry_with_an_image_shows_it(client):
    entry = make_entry(image=make_image("portrait.png"))

    response = view_entry(client, entry)

    assert f'src="{entry.image.url}"' in response.content.decode()


def test_an_entry_without_an_image_shows_its_type_icon(client):
    entry_type = make_entry_type(name="Faction", icon=make_image("banner.png"))
    entry = make_entry(entry_type=entry_type)

    content = view_entry(client, entry).content.decode()

    assert f'src="{entry_type.icon.url}"' in content
    assert "data-image-placeholder" not in content


def test_an_entry_without_an_image_or_type_icon_shows_the_placeholder(client):
    entry = make_entry()

    content = view_entry(client, entry).content.decode()

    assert "data-image-placeholder" in content
    assert "<img" not in content


def test_the_image_field_names_the_size_limit(client):
    client.force_login(make_user(tier=Tier.CONTRIBUTOR))

    content = client.get(CREATE_URL).content.decode()

    assert "up to 2.0" in content
