"""Shared test helpers. Plain functions, so tests read as ordinary Python."""

import io
import itertools

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image

from accounts.models import Tier, User
from wiki.models import Entry, EntryType

PASSWORD = "a-long-test-password-123"

_counter = itertools.count(1)


@pytest.fixture(autouse=True)
def _media_in_tmp_path(settings, tmp_path):
    """Uploaded files go to a temporary folder, never the real media folder."""
    settings.MEDIA_ROOT = tmp_path / "media"


def make_user(tier=Tier.VIEWER, email=None, username=None, password=PASSWORD, **extra):
    """Create a user at the given tier with a unique email and username."""
    n = next(_counter)
    return User.objects.create_user(
        email=email or f"user{n}@example.com",
        username=username or f"user{n}",
        password=password,
        tier=tier,
        **extra,
    )


def make_entry_type(name=None, **extra):
    """Create an entry type with a unique name."""
    return EntryType.objects.create(name=name or f"Type {next(_counter)}", **extra)


def make_entry(name="Aria Vell", entry_type=None, poster=None, **extra):
    """Create an entry. Makes a type and a Scribe poster if none are given."""
    extra.setdefault("summary", "A disgraced court cartographer.")
    return Entry.objects.create(
        name=name,
        entry_type=entry_type or make_entry_type(),
        poster=poster or make_user(tier=Tier.CONTRIBUTOR),
        **extra,
    )


def make_image(name="picture.png", image_format="PNG", size=(8, 8)):
    """A real image file, as an upload, built in memory with Pillow."""
    buffer = io.BytesIO()
    Image.new("RGB", size, "purple").save(buffer, format=image_format)
    return SimpleUploadedFile(name, buffer.getvalue())
