"""Shared test helpers. Plain functions, so tests read as ordinary Python."""

import itertools

from accounts.models import Tier, User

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
