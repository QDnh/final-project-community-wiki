"""Shared test helpers. Plain functions, so tests read as ordinary Python."""

import itertools

from accounts.models import Tier, User
from wiki.models import Entry, EntryType

PASSWORD = "a-long-test-password-123"

_counter = itertools.count(1)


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
