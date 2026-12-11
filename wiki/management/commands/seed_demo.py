# ruff: noqa: E501  (long lines here are sample text, easier to read unbroken)
"""Fill a development database with demo accounts and sample entries.

Run with: uv run python manage.py seed_demo
Refuses to run when DEBUG is off, so demo accounts with known passwords never reach a
real deployment.
"""

from datetime import timedelta
from importlib import import_module

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from accounts.models import Tier, User
from accounts.services import delete_user
from wiki.models import Entry, EntryType, Revision

# The four starting types, as the data migration seeds them. `manage.py flush` empties
# them along with everything else, so the command puts back any that are missing.
STARTING_TYPES = import_module("wiki.migrations.0002_seed_entry_types").STARTING_TYPES

DEMO_PASSWORD = "demo-password-123"

# key: (username, email, tier). One account per tier, plus a second Scribe (to show
# authors and edits by different people) and a Scribe who is deleted at the end (to
# show "(former member)" attribution).
DEMO_USERS = {
    "traveler": ("wanderer", "traveler@example.com", Tier.PENDING),
    "reader": ("lorekeeper", "reader@example.com", Tier.VIEWER),
    "scribe": ("inkwell", "scribe@example.com", Tier.CONTRIBUTOR),
    "scribe2": ("quillfeather", "scribe2@example.com", Tier.CONTRIBUTOR),
    "archivist": ("archivist", "archivist@example.com", Tier.MODERATOR),
    "former": ("oldhand", "former@example.com", Tier.CONTRIBUTOR),
}

# Each entry: its content, who posted it, its authors and creators, and the edits made
# after it was created. Bodies may link to entries listed earlier with {key}, which is
# replaced by that entry's URL. `days_ago` is when it was created; edits follow every
# `edit_gap` days, so "sort by created" and "sort by edited" give different orders.
DEMO_ENTRIES = [
    {
        "key": "aria",
        "name": "Aria Vell",
        "type": "character",
        "summary": "A disgraced court cartographer who maps places that should not exist.",
        "poster": "scribe",
        "authors": ["scribe2"],
        "creators": ["scribe"],
        "infobox": "Species: Human\nAge: 34\nAffiliation: The Cartographers' Guild\nStatus: Exiled",
        "body": (
            "## Early life\n"
            "Aria grew up on the docks of the Sunken Reach.\n"
            "She learned to draw coastlines before she could read.\n\n"
            "## Exile\n"
            "After mapping a street that appeared overnight, she was expelled from the Guild."
        ),
        "days_ago": 120,
        "edit_gap": 20,
        "edits": [
            ("scribe2", {"body_append": "## Later years\nShe now sells maps from a boat."}),
            ("scribe", {"infobox": "Species: Human\nAge: 35\nAffiliation: None\nStatus: Exiled"}),
        ],
    },
    {
        "key": "aria_mirror",
        "name": "Aria Vell",
        "type": "character",
        "summary": "The Aria of the Mirror Coast timeline, who never left the Guild.",
        "poster": "scribe2",
        "creators": ["scribe", "scribe2"],
        "infobox": (
            "Species: Human (reflected)\nAge: Unknown\nAffiliation: The Glass Court\n"
            "An alternate version, used only in the Mirror Coast arc."
        ),
        "body": (
            "## Overview\n"
            "A reflection of [Aria Vell]({aria}) who chose loyalty over curiosity.\n\n"
            "## Differences\n"
            "- Left-handed\n- Still a Guild member\n- Has never seen the sea"
        ),
        "days_ago": 90,
        "edit_gap": 4,
        "edits": [
            (
                "scribe2",
                {"summary": "The Aria of the Mirror Coast timeline, still loyal to the Guild."},
            ),
        ],
    },
    {
        "key": "hollowmere",
        "name": "Hollowmere",
        "type": "location",
        "summary": "A half-flooded city built on the roofs of an older one.",
        "poster": "archivist",
        "other_creators": "The community",
        "infobox": "Region: The Sunken Reach\nRuler: The Tide Council\nPopulation: About 40,000",
        "body": (
            "## Geography\n"
            "The lower city floods twice a day.\n"
            "Residents move between rooftops on rope bridges.\n\n"
            "## Notable residents\n"
            "- [Aria Vell]({aria})"
        ),
        "days_ago": 150,
        "edit_gap": 30,
        "edits": [
            ("scribe", {"body_append": "## Trade\nHollowmere exports salt, glass and rumors."}),
            (
                "archivist",
                {
                    "infobox": "Region: The Sunken Reach\nRuler: The Tide Council\nPopulation: About 42,000"
                },
            ),
            (
                "archivist",
                {"summary": "A half-flooded city built on the rooftops of an older one."},
            ),
        ],
    },
    {
        "key": "lantern_item",
        "name": "The Lantern",
        "type": "item",
        "summary": "A brass lantern whose light shows what a place looked like a century ago.",
        "poster": "scribe",
        "creators": ["scribe2"],
        "infobox": "Owner: [Aria Vell]({aria})\nOrigin: [Hollowmere]({hollowmere})\nMaterial: Brass, moonglass",
        "body": (
            "## Description\n"
            "The flame burns blue and gives off no heat.\n\n"
            "## History\n"
            "Found by [Aria Vell]({aria}) in the drowned archive of [Hollowmere]({hollowmere})."
        ),
        "days_ago": 80,
        "edit_gap": 10,
        "edits": [
            ("scribe", {"body_append": "## Limits\nIt only works at night."}),
        ],
    },
    {
        "key": "lantern_place",
        "name": "The Lantern",
        "type": "location",
        "summary": "The lighthouse at the mouth of the Sunken Reach.",
        "poster": "scribe2",
        "creators": ["scribe2"],
        "infobox": "Region: The Sunken Reach\nRuler: The lighthouse keepers\nPopulation: 6",
        "body": (
            "## Overview\n"
            "Not to be confused with [the item]({lantern_item}).\n"
            'Sailors call the lighthouse "the Lantern" for its blue light.'
        ),
        "days_ago": 70,
        "edit_gap": 2,
        "edits": [
            ("scribe2", {"body_append": "## Keepers\nThe six keepers never leave the island."}),
        ],
    },
    {
        "key": "tidecall",
        "name": "Tidecall",
        "type": "ability",
        "summary": "The power to ask the sea to rise or fall, at a price.",
        "poster": "former",
        "authors": ["scribe"],
        "creators": ["former"],
        "infobox": "Users: The Tide Council\nSource: An old bargain with the sea\nLimitations: Costs one memory per use",
        "body": (
            "## How it works\n"
            "The caller speaks a name into the water.\n"
            "The tide answers within the hour.\n\n"
            "## Known users\n"
            "Most of the council of [Hollowmere]({hollowmere})."
        ),
        "days_ago": 200,
        "edit_gap": 40,
        "edits": [
            (
                "former",
                {"body_append": "## Risks\nCallers who use it too often forget their own names."},
            ),
            (
                "scribe",
                {"summary": "The power to ask the sea to rise or fall, at the cost of a memory."},
            ),
        ],
    },
    {
        "key": "guild_hall",
        "name": "The Cartographers' Guild Hall",
        "type": "location",
        "summary": "A tower of maps where every floor shows a different century.",
        "poster": "archivist",
        "creators": ["archivist"],
        "infobox": "Region: Upper Hollowmere\nRuler: The Guildmaster\nPopulation: About 300",
        "body": (
            "## The tower\n"
            "Each floor is drawn as the city looked in a different century.\n\n"
            "## Former members\n"
            "- [Aria Vell]({aria})"
        ),
        "days_ago": 140,
        "edit_gap": 15,
        "edits": [
            ("archivist", {"body_append": "## Rules\nNo map may leave the tower unsigned."}),
        ],
    },
    {
        "key": "ink_reading",
        "name": "Ink Reading",
        "type": "ability",
        "summary": "Reading the intent of whoever drew a map from the ink alone.",
        "poster": "scribe",
        "creators": ["scribe"],
        "other_creators": "Discord brainstorm night",
        "infobox": "Users: [Aria Vell]({aria})\nSource: Training\nLimitations: Needs the original document",
        "body": "## Technique\nThe reader traces each line with a fingertip.\nPressure and hesitation tell the story.",
        "days_ago": 60,
        "edit_gap": 25,
        "edits": [
            ("scribe", {"body_append": "## Weakness\nCopies and prints reveal nothing."}),
        ],
    },
    {
        "key": "corvin",
        "name": "Corvin Ash",
        "type": "character",
        "summary": "A smuggler who owes favors to every crew in the Reach.",
        "poster": "scribe2",
        "authors": ["scribe", "former"],
        "creators": ["scribe2"],
        "infobox": "Species: Human\nAge: 41\nAffiliation: Nobody, officially\nStatus: Wanted",
        "body": (
            "## Background\n"
            "Corvin ran salt out of [Hollowmere]({hollowmere}) for twenty years.\n\n"
            "## Relationships\n"
            "Old friend of [Aria Vell]({aria})."
        ),
        "days_ago": 110,
        "edit_gap": 12,
        "edits": [
            ("former", {"body_append": "## Ship\nHe captains the *Low Water*."}),
            (
                "scribe",
                {
                    "infobox": "Species: Human\nAge: 42\nAffiliation: Nobody, officially\nStatus: Wanted"
                },
            ),
            (
                "scribe2",
                {"summary": "A smuggler who owes favors to every crew in the Sunken Reach."},
            ),
        ],
    },
    {
        "key": "glass_court",
        "name": "The Glass Court",
        "type": "location",
        "summary": "The mirrored palace that rules the Mirror Coast.",
        "poster": "scribe2",
        "creators": ["scribe2"],
        "infobox": "Region: The Mirror Coast\nRuler: The Reflected Queen\nPopulation: Unknown",
        "body": "## Overview\nHome of the [other Aria]({aria_mirror}).\nEvery wall is a mirror; some show other rooms.",
        "days_ago": 85,
        "edit_gap": 6,
        "edits": [
            (
                "scribe2",
                {"body_append": "## Etiquette\nNever turn your back on a mirror at court."},
            ),
        ],
    },
    {
        "key": "compass",
        "name": "The Unfinished Compass",
        "type": "item",
        "summary": "A compass with no needle that still points somewhere.",
        "poster": "scribe",
        "creators": ["scribe"],
        "infobox": "Owner: Unknown\nOrigin: The Cartographers' Guild\nMaterial: Silver",
        "body": "## Description\nThe face is blank.\nHolders feel a pull toward places they have lost.",
        "days_ago": 45,
        "edit_gap": 3,
        "edits": [
            (
                "archivist",
                {"body_append": "## Whereabouts\nLast seen in the [Guild Hall]({guild_hall})."},
            ),
            (
                "scribe",
                {
                    "infobox": "Owner: Unknown\nOrigin: The Cartographers' Guild\nMaterial: Silver, glass"
                },
            ),
        ],
    },
    {
        "key": "maren",
        "name": "Maren Tull",
        "type": "character",
        "summary": "The youngest member of the Tide Council.",
        "poster": "archivist",
        "authors": ["scribe2"],
        "other_creators": "A guest writer from the old forum",
        "infobox": "Species: Human\nAge: 19\nAffiliation: The Tide Council\nStatus: Active",
        "body": "## Role\nMaren keeps the council's records.\nShe has used [Tidecall]({tidecall}) only once.",
        "days_ago": 30,
        "edit_gap": 8,
        "edits": [
            (
                "scribe2",
                {"body_append": "## Secrets\nShe is writing down what the council forgets."},
            ),
        ],
    },
    {
        "key": "stillwater",
        "name": "Stillwater Step",
        "type": "ability",
        "summary": "Walking on calm water, as long as nobody is watching.",
        "poster": "scribe2",
        "creators": ["scribe2", "scribe"],
        "infobox": "Users: [Corvin Ash]({corvin})\nSource: Unknown\nLimitations: Fails if observed",
        "body": "## Use\nSmugglers use it to cross harbors at night.",
        "days_ago": 20,
        "edit_gap": 5,
        "edits": [
            ("scribe", {"body_append": "## Origin\nNobody admits to having taught it."}),
        ],
    },
    {
        "key": "ferro",
        "name": "Old Ferro",
        "type": "character",
        "summary": "A retired lighthouse keeper who talks to the sea.",
        "poster": "former",
        "creators": ["former"],
        "infobox": "Species: Human\nAge: 78\nAffiliation: [The Lantern]({lantern_place})\nStatus: Retired",
        "body": "## Life\nFerro kept the light for fifty years.\nHe claims the sea taught him [Tidecall]({tidecall}).",
        "days_ago": 95,
        "edit_gap": 9,
        "edits": [
            (
                "former",
                {"body_append": "## Today\nHe lives in a boat that never leaves the harbor."},
            ),
        ],
    },
    {
        "key": "moonglass",
        "name": "Moonglass Shard",
        "type": "item",
        "summary": "A sliver of glass that glows under the new moon.",
        "poster": "scribe",
        "other_creators": "The community",
        "infobox": "Owner: Various\nOrigin: The Mirror Coast\nMaterial: Moonglass\nUsed in [The Lantern]({lantern_item}).",
        "body": "## Properties\nMoonglass remembers light.\nIt is worth more than gold in [Hollowmere]({hollowmere}).",
        "days_ago": 10,
        "edit_gap": 2,
        "edits": [
            (
                "archivist",
                {"summary": "A sliver of glass that glows under the new moon. Very rare."},
            ),
        ],
    },
    {
        # Soft-deleted, so the superuser can try restoring it in the admin.
        "key": "draft",
        "name": "Unnamed Smuggler (draft)",
        "type": "character",
        "summary": "A placeholder that was deleted before it was finished.",
        "poster": "scribe",
        "creators": ["scribe"],
        "infobox": "Species: Human",
        "body": "## Notes\nTo be written.",
        "days_ago": 5,
        "edit_gap": 1,
        "edits": [],
        "deleted_by": "scribe",
    },
]


class Command(BaseCommand):
    help = (
        "Fill a development database with one demo account per tier and sample entries. "
        "Refuses to run when DEBUG is off."
    )

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError(
                "seed_demo only runs with DEBUG on: it creates accounts with known passwords."
            )
        emails = [email for _, email, _ in DEMO_USERS.values()]
        usernames = [username for username, _, _ in DEMO_USERS.values()]
        if (
            User.objects.filter(email__in=emails).exists()
            or User.objects.filter(username__in=usernames).exists()
        ):
            raise CommandError(
                "Demo data already exists. To start over, run `manage.py flush` first."
            )

        self.entries = {}  # Created so far, by key, so later bodies can link to them.
        with transaction.atomic():
            for name, slug, labels in STARTING_TYPES:
                EntryType.objects.get_or_create(
                    slug=slug, defaults={"name": name, "suggested_labels": labels}
                )
            users = self.create_users()
            for spec in DEMO_ENTRIES:
                self.create_entry(spec, users)
            # Deleted last, so the former member could post and edit entries first.
            delete_user(users["archivist"], users["former"])

        self.stdout.write(self.style.SUCCESS("Demo data created."))
        self.stdout.write(f"Every demo account uses the password: {DEMO_PASSWORD}")
        for key, (username, email, tier) in DEMO_USERS.items():
            note = " (deleted, cannot sign in)" if key == "former" else ""
            self.stdout.write(f"  {Tier(tier).label:<10} {username:<14} {email}{note}")

    def create_users(self):
        return {
            key: User.objects.create_user(
                username=username, email=email, password=DEMO_PASSWORD, tier=tier
            )
            for key, (username, email, tier) in DEMO_USERS.items()
        }

    def create_entry(self, spec, users):
        """Create one entry and its revisions, dated as if written over time."""
        links = {key: e.get_absolute_url() for key, e in self.entries.items()}
        start = timezone.now() - timedelta(days=spec["days_ago"])
        gap = timedelta(days=spec["edit_gap"])

        entry = Entry.objects.create(
            name=spec["name"],
            entry_type=EntryType.objects.get(slug=spec["type"]),
            summary=spec["summary"],
            body=spec["body"].format_map(links),
            infobox=spec["infobox"].format_map(links),
            other_creators=spec.get("other_creators", ""),
            poster=users[spec["poster"]],
        )
        entry.creators.set(users[key] for key in spec.get("creators", []))
        entry.authors.set(users[key] for key in spec.get("authors", []))
        revisions = [entry.save_revision(editor=entry.poster)]

        for editor_key, changes in spec["edits"]:
            for field in ("summary", "infobox"):
                if field in changes:
                    setattr(entry, field, changes[field].format_map(links))
            if "body_append" in changes:
                entry.body += "\n\n" + changes["body_append"].format_map(links)
            entry.save()
            revisions.append(entry.save_revision(editor=users[editor_key]))

        # Backdate the entry and its revisions.
        for n, revision in enumerate(revisions):
            Revision.objects.filter(pk=revision.pk).update(created_at=start + n * gap)
        Entry.all_objects.filter(pk=entry.pk).update(
            created_at=start, updated_at=start + (len(revisions) - 1) * gap
        )

        if "deleted_by" in spec:
            entry.soft_delete(users[spec["deleted_by"]])
        self.entries[spec["key"]] = entry
