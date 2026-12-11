import pytest
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone

from accounts.models import Tier
from conftest import make_entry, make_user
from wiki.models import Entry, EntryType

pytestmark = pytest.mark.django_db


@pytest.fixture
def reader(client):
    user = make_user(tier=Tier.VIEWER)
    client.force_login(user)
    return user


# --- URLs and redirects ---


def test_canonical_url_combines_id_and_name_slug():
    entry = make_entry(name="Aria Vell")

    assert entry.get_absolute_url() == f"/entries/{entry.pk}/aria-vell/"


def test_canonical_url_shows_the_entry(client, reader):
    entry = make_entry(name="Aria Vell")

    response = client.get(entry.get_absolute_url())

    assert response.status_code == 200
    assert response.context["entry"] == entry


def test_id_only_url_redirects_to_canonical_url(client, reader):
    entry = make_entry(name="Aria Vell")

    response = client.get(f"/entries/{entry.pk}/")

    assert response.status_code == 301
    assert response.url == entry.get_absolute_url()


def test_outdated_slug_redirects_to_canonical_url(client, reader):
    entry = make_entry(name="Aria Vell")

    response = client.get(f"/entries/{entry.pk}/some-old-name/")

    assert response.status_code == 301
    assert response.url == entry.get_absolute_url()


def test_old_links_keep_working_after_a_rename(client, reader):
    entry = make_entry(name="Aria Vell")
    old_url = entry.get_absolute_url()

    entry.name = "Aria Vell (Shadow Realm)"
    entry.save()

    response = client.get(old_url, follow=True)
    assert response.redirect_chain == [(f"/entries/{entry.pk}/aria-vell-shadow-realm/", 301)]
    assert response.status_code == 200


def test_name_without_slug_characters_still_gets_a_url(client, reader):
    entry = make_entry(name="???")

    assert entry.get_absolute_url() == f"/entries/{entry.pk}/entry/"
    assert client.get(entry.get_absolute_url()).status_code == 200


def test_unknown_id_returns_themed_404(client, reader):
    response = client.get("/entries/99999/anything/")

    assert response.status_code == 404
    assert b"not in the archive" in response.content
    assert b'href="/"' in response.content


def test_soft_deleted_entry_returns_404(client, reader):
    entry = make_entry()
    entry.deleted_at = timezone.now()
    entry.save()

    assert client.get(entry.get_absolute_url()).status_code == 404
    assert client.get(f"/entries/{entry.pk}/").status_code == 404


def test_default_manager_hides_soft_deleted_entries():
    entry = make_entry(deleted_at=timezone.now())

    assert not Entry.objects.filter(pk=entry.pk).exists()
    assert Entry.all_objects.filter(pk=entry.pk).exists()


# --- Access by tier ---


def test_anonymous_visitor_is_sent_to_login(client):
    entry = make_entry()

    response = client.get(entry.get_absolute_url())

    assert response.status_code == 302
    assert response.url.startswith(reverse("accounts:login"))


def test_traveler_is_redirected_to_pending_page(client):
    entry = make_entry()
    client.force_login(make_user(tier=Tier.PENDING))

    response = client.get(entry.get_absolute_url())

    assert response.status_code == 302
    assert response.url == reverse("accounts:pending")


@pytest.mark.parametrize("tier", [Tier.VIEWER, Tier.CONTRIBUTOR, Tier.MODERATOR])
def test_approved_members_can_view_entries(client, tier):
    entry = make_entry()
    client.force_login(make_user(tier=tier))

    assert client.get(entry.get_absolute_url()).status_code == 200


# --- Page content ---


def test_page_shows_header_breadcrumbs_and_copy_link(client, reader):
    character = EntryType.objects.get(slug="character")
    entry = make_entry(
        name="Aria Vell",
        entry_type=character,
        summary="A disgraced court cartographer.",
        body="She mapped the Shifting Coast.",
        infobox="Species: Half-elf",
    )

    content = client.get(entry.get_absolute_url()).content.decode()

    assert "Aria Vell" in content
    assert "Character" in content
    assert "A disgraced court cartographer." in content
    assert "She mapped the Shifting Coast." in content
    assert '<th class="w-28 align-top">Species</th><td>Half-elf</td>' in content
    assert 'href="/?type=character"' in content
    assert f'data-copy-link="http://testserver{entry.get_absolute_url()}"' in content


def test_body_html_is_escaped(client, reader):
    entry = make_entry(body="<script>alert('x')</script>")

    content = client.get(entry.get_absolute_url()).content.decode()

    assert "<script>alert" not in content


# --- Error pages ---


def test_403_page_names_the_required_tier(client, reader):
    # The user management page needs Archivist; a Reader is refused.
    response = client.get(reverse("accounts:user_list"))

    assert response.status_code == 403
    content = response.content.decode()
    assert "Archivist tier and above" in content
    assert "Your tier is Reader" in content


def test_500_page_renders_without_a_request():
    # Django renders 500.html with no request or context processors.
    html = render_to_string("500.html")

    assert "Something went wrong" in html


# --- Markdown body, contents box and infobox ---


def test_page_renders_the_body_as_markdown_with_a_contents_box(client, reader):
    entry = make_entry(body="Intro.\n\n## Early Life\nBorn at sea.\nRaised on land.")

    content = client.get(entry.get_absolute_url()).content.decode()

    assert '<h2 id="early-life">Early Life</h2>' in content
    assert "Born at sea.<br" in content
    assert '<a class="link link-hover" href="#early-life">Early Life</a>' in content


def test_page_without_headings_has_no_contents_box(client, reader):
    entry = make_entry(body="Just a short note.")

    content = client.get(entry.get_absolute_url()).content.decode()

    assert 'aria-label="Contents"' not in content


def test_infobox_shows_creators_first_then_rows_and_notes(client, reader):
    creator = make_user(username="loremaster")
    entry = make_entry(
        infobox="Home: [Shifting Coast](/entries/2/shifting-coast/)\nOnce exiled",
        other_creators="the community",
    )
    entry.creators.add(creator)

    content = client.get(entry.get_absolute_url()).content.decode()

    creators_row = content.index('<th class="w-28 align-top">Creators</th>')
    home_row = content.index('<th class="w-28 align-top">Home</th>')
    assert creators_row < home_row
    assert "<td>loremaster, the community</td>" in content
    assert '<a href="/entries/2/shifting-coast/" rel="noopener noreferrer">' in content
    assert ">Once exiled</td>" in content


def test_single_creator_is_labelled_creator(client, reader):
    entry = make_entry(other_creators="the community")

    content = client.get(entry.get_absolute_url()).content.decode()

    assert '<th class="w-28 align-top">Creator</th>' in content
    assert "<td>the community</td>" in content


def test_infobox_labels_are_escaped(client, reader):
    entry = make_entry(infobox="<b>Bold</b> label: value")

    content = client.get(entry.get_absolute_url()).content.decode()

    assert "&lt;b&gt;Bold&lt;/b&gt; label" in content
