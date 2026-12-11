import pytest
from django.urls import reverse

from accounts.models import Tier, User
from conftest import PASSWORD, make_user

pytestmark = pytest.mark.django_db


def signup(client, email="Bob@X.com", username="bob"):
    return client.post(
        reverse("accounts:signup"),
        {"email": email, "username": username, "password1": PASSWORD, "password2": PASSWORD},
    )


def test_signup_creates_traveler_with_lowercased_email(client):
    response = signup(client)

    assert response.status_code == 302
    assert response.url == reverse("accounts:pending")
    user = User.objects.get(username="bob")
    assert user.email == "bob@x.com"
    assert user.tier == Tier.PENDING


def test_signup_signs_the_new_user_in(client):
    signup(client)

    response = client.get(reverse("accounts:pending"))

    assert response.status_code == 200
    assert b"bob" in response.content


def test_same_email_in_different_case_cannot_register_twice(client):
    make_user(email="bob@x.com")

    response = signup(client, email="BOB@X.com", username="another")

    assert response.status_code == 200
    assert "already in use" in response.content.decode()
    assert User.objects.filter(email__iexact="bob@x.com").count() == 1


def test_taken_username_is_refused(client):
    make_user(username="bob")

    response = signup(client, email="new@x.com", username="bob")

    assert response.status_code == 200
    assert User.objects.filter(username="bob").count() == 1


def test_email_is_lowercased_on_save():
    user = make_user(email="MiXeD@Example.COM")

    assert user.email == "mixed@example.com"
