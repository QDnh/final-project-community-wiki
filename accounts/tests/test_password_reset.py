import re

import pytest
from django.core import mail
from django.urls import reverse

from conftest import make_user

pytestmark = pytest.mark.django_db

NEW_PASSWORD = "a-brand-new-password-456"


def request_reset(client, email):
    return client.post(reverse("accounts:password_reset"), {"email": email})


def test_reset_email_contains_a_working_link(client):
    user = make_user(email="bob@x.com", username="bob")

    response = request_reset(client, "Bob@X.com")

    assert response.status_code == 302
    assert response.url == reverse("accounts:password_reset_done")
    assert len(mail.outbox) == 1
    link = re.search(r"https?://[^/\s]+(/\S+)", mail.outbox[0].body).group(1)

    # The first visit swaps the token for a session-stored one and redirects.
    confirm_page = client.get(link, follow=True)
    assert confirm_page.context["validlink"]
    response = client.post(
        confirm_page.redirect_chain[-1][0],
        {"new_password1": NEW_PASSWORD, "new_password2": NEW_PASSWORD},
    )

    assert response.status_code == 302
    assert response.url == reverse("accounts:password_reset_complete")
    user.refresh_from_db()
    assert user.check_password(NEW_PASSWORD)


def test_unknown_email_sends_nothing_but_looks_the_same(client):
    response = request_reset(client, "nobody@x.com")

    assert response.status_code == 302
    assert response.url == reverse("accounts:password_reset_done")
    assert mail.outbox == []


def test_invalid_link_shows_message(client):
    response = client.get(
        reverse("accounts:password_reset_confirm", args=["MQ", "bad-token"]), follow=True
    )

    assert response.status_code == 200
    assert "no longer valid" in response.content.decode()


def test_login_page_links_to_password_reset(client):
    response = client.get(reverse("accounts:login"))

    assert reverse("accounts:password_reset") in response.content.decode()
