import pytest

from accounts.models import Tier
from conftest import make_entry, make_user
from wiki.tests.test_entry_edit import edit_url, form_data

pytestmark = pytest.mark.django_db


def test_a_save_based_on_an_old_revision_is_refused_and_keeps_the_text(client):
    entry = make_entry(other_creators="The community", body="Original.")
    entry.save_revision(editor=entry.poster)  # Revision 1: both writers start here.
    rival = make_user(tier=Tier.MODERATOR, username="bob")
    entry.body = "Bob's version."
    entry.save()
    entry.save_revision(editor=rival)  # Revision 2, saved while the poster was editing.
    client.force_login(entry.poster)

    response = client.post(
        edit_url(entry), form_data(entry, body="My careful rewrite.", base_revision=1)
    )

    assert response.status_code == 200  # The form is shown again, not saved.
    page = response.content.decode()
    assert "My careful rewrite." in page  # The user's text is kept.
    assert "bob saved" in page  # Names who saved in the meantime.
    entry.refresh_from_db()
    assert entry.body == "Bob's version."
    assert entry.revisions.count() == 2  # No revision was written.


def test_after_a_conflict_the_returned_form_can_be_saved(client):
    entry = make_entry(other_creators="The community", body="Original.")
    entry.save_revision(editor=entry.poster)
    entry.save_revision(editor=make_user(tier=Tier.MODERATOR))  # Someone else's save.
    client.force_login(entry.poster)
    refused = client.post(edit_url(entry), form_data(entry, body="Merged.", base_revision=1))

    # Submit the returned form as the browser would: with its hidden revision number.
    base = refused.context["form"]["base_revision"].value()
    response = client.post(edit_url(entry), form_data(entry, body="Merged.", base_revision=base))

    assert response.status_code == 302
    entry.refresh_from_db()
    assert entry.body == "Merged."
    assert entry.current_revision_number() == 3
