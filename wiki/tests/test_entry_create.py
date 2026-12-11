import pytest
from django.urls import reverse

from accounts.models import Tier
from conftest import make_user
from wiki.models import Entry, EntryType

pytestmark = pytest.mark.django_db

CREATE_URL = reverse("wiki:entry_create")


# --- Access by tier ---


def test_reader_gets_403_on_the_create_page(client):
    client.force_login(make_user(tier=Tier.VIEWER))

    assert client.get(CREATE_URL).status_code == 403
    assert client.post(CREATE_URL, {}).status_code == 403


@pytest.mark.parametrize("tier", [Tier.CONTRIBUTOR, Tier.MODERATOR])
def test_scribes_and_archivists_can_open_the_create_page(client, tier):
    client.force_login(make_user(tier=tier))

    assert client.get(CREATE_URL).status_code == 200


# --- Saving: poster and revision 1 ---


def test_creating_an_entry_sets_the_poster_and_writes_revision_1(client):
    scribe = make_user(tier=Tier.CONTRIBUTOR)
    creator = make_user(tier=Tier.VIEWER, username="loremaster")
    character = EntryType.objects.get(slug="character")
    client.force_login(scribe)

    response = client.post(
        CREATE_URL,
        {
            "name": "Aria Vell",
            "entry_type": character.pk,
            "summary": "A disgraced court cartographer.",
            "body": "She mapped the Shifting Coast.",
            "infobox": "Species: Half-elf",
            "creators": [creator.pk],
            "other_creators": "The community",
        },
    )

    entry = Entry.objects.get(name="Aria Vell")
    assert response.status_code == 302
    assert response.url == entry.get_absolute_url()
    assert entry.poster == scribe
    assert list(entry.authors.all()) == []

    revisions = list(entry.revisions.all())
    assert len(revisions) == 1
    revision = revisions[0]
    assert revision.number == 1
    assert revision.editor == scribe
    assert revision.name == "Aria Vell"
    assert revision.entry_type == character
    assert revision.summary == "A disgraced court cartographer."
    assert revision.body == "She mapped the Shifting Coast."
    assert revision.infobox == "Species: Half-elf"
    assert list(revision.creators.all()) == [creator]
    assert revision.other_creators == "The community"
    assert list(revision.authors.all()) == []
    assert entry.updated_at == revision.created_at


# --- Validation: at least one creator ---


def test_saving_without_any_creator_is_refused_with_inline_and_summary_errors(client):
    client.force_login(make_user(tier=Tier.CONTRIBUTOR))
    character = EntryType.objects.get(slug="character")

    response = client.post(
        CREATE_URL,
        {
            "name": "Aria Vell",
            "entry_type": character.pk,
            "summary": "A disgraced court cartographer.",
            "body": "My draft text.",
            "infobox": "",
            "other_creators": "   ",
        },
    )

    assert response.status_code == 200
    assert not Entry.all_objects.filter(name="Aria Vell").exists()
    form = response.context["form"]
    assert "Give at least one creator" in form.errors["creators"][0]
    content = response.content.decode()
    assert "Please fix the problems below before saving." in content  # Top-of-form summary.
    assert content.count("Give at least one creator") == 2  # Summary + next to the field.
    assert "My draft text." in content  # The user's text is kept.


# --- Other create-page behavior ---


def valid_data(**overrides):
    data = {
        "name": "Aria Vell",
        "entry_type": EntryType.objects.get(slug="character").pk,
        "summary": "A disgraced court cartographer.",
        "body": "",
        "infobox": "",
        "other_creators": "The community",
    }
    data.update(overrides)
    return data


def test_free_text_creator_alone_is_enough(client):
    client.force_login(make_user(tier=Tier.CONTRIBUTOR))

    response = client.post(CREATE_URL, valid_data())

    assert response.status_code == 302
    assert Entry.objects.get(name="Aria Vell").other_creators == "The community"


def test_linked_creator_alone_is_enough(client):
    creator = make_user(tier=Tier.VIEWER)
    client.force_login(make_user(tier=Tier.CONTRIBUTOR))

    response = client.post(CREATE_URL, valid_data(other_creators="", creators=[creator.pk]))

    assert response.status_code == 302
    assert list(Entry.objects.get(name="Aria Vell").creators.all()) == [creator]


def test_the_poster_cannot_be_chosen_in_the_form(client):
    scribe = make_user(tier=Tier.CONTRIBUTOR)
    someone_else = make_user(tier=Tier.CONTRIBUTOR)
    client.force_login(scribe)

    client.post(CREATE_URL, valid_data(poster=someone_else.pk))

    assert Entry.objects.get(name="Aria Vell").poster == scribe


def test_travelers_and_deleted_members_are_not_offered_as_creators(client):
    reader = make_user(tier=Tier.VIEWER)
    traveler = make_user(tier=Tier.PENDING)
    inactive = make_user(tier=Tier.CONTRIBUTOR, is_active=False)
    client.force_login(make_user(tier=Tier.CONTRIBUTOR))

    choices = client.get(CREATE_URL).context["form"].fields["creators"].queryset

    assert reader in choices
    assert traveler not in choices
    assert inactive not in choices


def test_successful_save_shows_entry_saved_toast_and_created_date(client):
    client.force_login(make_user(tier=Tier.CONTRIBUTOR))

    response = client.post(CREATE_URL, valid_data(), follow=True)

    content = response.content.decode()
    assert "Entry saved." in content
    entry = Entry.objects.get(name="Aria Vell")
    assert f'datetime="{entry.created_at.isoformat()}"' in content
    assert entry.created_at.strftime("%B") in content


@pytest.mark.parametrize(
    ("tier", "shown"),
    [(Tier.VIEWER, False), (Tier.CONTRIBUTOR, True), (Tier.MODERATOR, True)],
)
def test_new_entry_button_is_shown_only_to_scribes_and_above(client, tier, shown):
    client.force_login(make_user(tier=tier))

    content = client.get(reverse("home")).content.decode()

    assert (f'href="{CREATE_URL}"' in content) is shown


# --- Admin ---


@pytest.fixture
def admin_client(client):
    superuser = make_user(tier=Tier.MODERATOR, is_staff=True, is_superuser=True)
    client.force_login(superuser)
    client.superuser = superuser
    return client


def test_admin_create_and_edit_each_write_a_revision(admin_client):
    admin_client.post(reverse("admin:wiki_entry_add"), valid_data())
    entry = Entry.objects.get(name="Aria Vell")

    admin_client.post(
        reverse("admin:wiki_entry_change", args=[entry.pk]),
        valid_data(name="Aria Vell (Shadow Realm)"),
    )

    numbers_and_names = [(r.number, r.name) for r in entry.revisions.all()]
    assert numbers_and_names == [(2, "Aria Vell (Shadow Realm)"), (1, "Aria Vell")]
    assert entry.revisions.first().editor == admin_client.superuser


def test_admin_refuses_an_entry_without_creators(admin_client):
    response = admin_client.post(reverse("admin:wiki_entry_add"), valid_data(other_creators=""))

    assert response.status_code == 200
    assert not Entry.objects.filter(name="Aria Vell").exists()


# --- Infobox pre-fill and formatting help ---


def test_type_suggested_labels_become_a_blank_infobox_template():
    entry_type = EntryType(name="Faction", suggested_labels="Leader\n\n  Base  \n")

    assert entry_type.infobox_template() == "Leader: \nBase: \n"


def test_create_page_carries_infobox_templates_and_formatting_help(client):
    client.force_login(make_user(tier=Tier.CONTRIBUTOR))
    character = EntryType.objects.get(slug="character")

    response = client.get(CREATE_URL)

    assert response.context["infobox_templates"][str(character.pk)].startswith("Species: \n")
    content = response.content.decode()
    assert 'id="infobox-templates"' in content
    assert "Formatting help" in content
