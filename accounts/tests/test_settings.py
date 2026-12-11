import pytest
from django.urls import reverse

from accounts.models import Tier, User
from conftest import PASSWORD, make_entry, make_user

pytestmark = pytest.mark.django_db

URL = reverse("accounts:settings")


def save_settings(client, user, **data):
    data.setdefault("username", user.username)
    data.setdefault("email", user.email)
    data.setdefault("current_password", "")
    return client.post(URL, data)


@pytest.fixture
def bob(client):
    user = make_user(email="bob@x.com", username="bob")
    client.force_login(user)
    return user


def test_settings_page_needs_login(client):
    response = client.get(URL)

    assert response.status_code == 302
    assert response.url.startswith(reverse("accounts:login"))


def test_traveler_can_reach_settings(client):
    client.force_login(make_user(tier=Tier.PENDING))

    assert client.get(URL).status_code == 200


def test_username_change_needs_no_password(client, bob):
    response = save_settings(client, bob, username="robert")

    assert response.status_code == 302
    bob.refresh_from_db()
    assert bob.username == "robert"


def test_username_change_shows_in_attribution(client, bob):
    entry = make_entry(poster=bob)
    save_settings(client, bob, username="robert")

    content = client.get(entry.get_absolute_url(), follow=True).content.decode()

    assert "robert" in content


def test_email_change_with_correct_password_is_saved_lowercased(client, bob):
    response = save_settings(client, bob, email="New@X.com", current_password=PASSWORD)

    assert response.status_code == 302
    bob.refresh_from_db()
    assert bob.email == "new@x.com"


def test_email_change_without_password_is_refused(client, bob):
    response = save_settings(client, bob, email="new@x.com")

    assert response.status_code == 200
    assert "Enter your current password" in response.content.decode()
    bob.refresh_from_db()
    assert bob.email == "bob@x.com"


def test_email_change_with_wrong_password_is_refused(client, bob):
    response = save_settings(client, bob, email="new@x.com", current_password="wrong-password")

    assert response.status_code == 200
    assert "incorrect" in response.content.decode()
    bob.refresh_from_db()
    assert bob.email == "bob@x.com"


def test_email_case_change_alone_needs_no_password(client, bob):
    response = save_settings(client, bob, email="BOB@X.com")

    assert response.status_code == 302


def test_taken_username_gives_field_error(client, bob):
    make_user(username="alice")

    response = save_settings(client, bob, username="alice")

    assert response.status_code == 200
    assert "This username is already in use." in response.content.decode()
    bob.refresh_from_db()
    assert bob.username == "bob"


def test_taken_email_gives_field_error_in_any_case(client, bob):
    make_user(email="alice@x.com")

    response = save_settings(client, bob, email="ALICE@x.com", current_password=PASSWORD)

    assert response.status_code == 200
    assert "already in use" in response.content.decode()
    assert User.objects.filter(email="alice@x.com").count() == 1


def test_refused_change_does_not_show_new_username_in_navbar(client, bob):
    response = save_settings(client, bob, username="robert", email="new@x.com")

    assert response.status_code == 200
    assert response.context["user"].username == "bob"
