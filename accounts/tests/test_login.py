import pytest
from django.urls import reverse

from conftest import PASSWORD, make_user

pytestmark = pytest.mark.django_db


def login(client, username):
    return client.post(reverse("accounts:login"), {"username": username, "password": PASSWORD})


def test_login_with_email_and_password(client):
    make_user(email="bob@x.com", username="bob")

    response = login(client, "bob@x.com")

    assert response.status_code == 302
    assert "_auth_user_id" in client.session


def test_login_email_is_case_insensitive(client):
    make_user(email="bob@x.com", username="bob")

    login(client, "Bob@X.COM")

    assert "_auth_user_id" in client.session


def test_login_with_username_is_refused(client):
    make_user(email="bob@x.com", username="bob")

    response = login(client, "bob")

    assert response.status_code == 200
    assert "_auth_user_id" not in client.session
