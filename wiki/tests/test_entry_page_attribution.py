import pytest

from accounts.models import Tier
from conftest import make_entry, make_user

pytestmark = pytest.mark.django_db


def entry_page(client, entry):
    return client.get(entry.get_absolute_url()).content.decode()


# --- Action buttons: only the ones the user may use ---


@pytest.mark.parametrize(
    ("who", "can_edit", "can_manage"),
    [
        ("reader", False, False),
        ("unrelated scribe", False, False),
        ("author", True, False),
        ("poster", True, True),
        ("archivist", True, True),
    ],
)
def test_entry_page_shows_only_allowed_buttons(client, who, can_edit, can_manage):
    entry = make_entry()
    user = {
        "reader": make_user(tier=Tier.VIEWER),
        "unrelated scribe": make_user(tier=Tier.CONTRIBUTOR),
        "author": make_user(tier=Tier.CONTRIBUTOR),
        "poster": entry.poster,
        "archivist": make_user(tier=Tier.MODERATOR),
    }[who]
    if who == "author":
        entry.authors.add(user)
    client.force_login(user)

    content = entry_page(client, entry)

    assert (f"/entries/{entry.pk}/edit/" in content) is can_edit
    assert (f"/entries/{entry.pk}/authors/" in content) is can_manage
    assert "Copy link" in content  # Everyone who can read can copy the link.


# --- Footer ---


def test_footer_lists_edits_newest_first_with_older_ones_collapsed(client):
    entry = make_entry()
    editors = [make_user(tier=Tier.CONTRIBUTOR, username=f"editor-{n}") for n in range(1, 6)]
    entry.save_revision(editor=entry.poster)  # Revision 1: the creation, not an edit.
    for editor in editors:
        entry.save_revision(editor=editor)
    client.force_login(make_user(tier=Tier.VIEWER))

    content = entry_page(client, entry)

    assert "Edited (5)" in content
    assert content.index("editor-5") < content.index("editor-4") < content.index("editor-3")
    more = content.index("Show 2 more")
    assert content.index("editor-3") < more < content.index("editor-2")
    assert content.index("editor-2") < content.index("editor-1")


def test_footer_says_when_an_entry_was_never_edited(client):
    entry = make_entry()
    entry.save_revision(editor=entry.poster)
    client.force_login(make_user(tier=Tier.VIEWER))

    assert "Not edited since it was created." in entry_page(client, entry)


def test_footer_lists_the_poster_first_with_a_badge_then_the_authors(client):
    poster = make_user(tier=Tier.CONTRIBUTOR, username="zed-poster")
    entry = make_entry(poster=poster)
    entry.authors.add(make_user(tier=Tier.CONTRIBUTOR, username="amy-author"))
    entry.authors.add(make_user(tier=Tier.VIEWER, username="bo-demoted"))
    client.force_login(make_user(tier=Tier.VIEWER))

    footer = entry_page(client, entry).split("<footer", 1)[1]

    assert footer.index("zed-poster") < footer.index("poster</span>")
    assert footer.index("poster</span>") < footer.index("amy-author") < footer.index("bo-demoted")
