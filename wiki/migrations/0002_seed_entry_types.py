"""Seed the four starting entry types so the wiki works on a fresh database."""

from django.db import migrations

STARTING_TYPES = [
    ("Character", "character", "Species\nAge\nAffiliation\nStatus"),
    ("Location", "location", "Region\nRuler\nPopulation"),
    ("Item", "item", "Owner\nOrigin\nMaterial"),
    ("Ability", "ability", "Users\nSource\nLimitations"),
]


def seed(apps, schema_editor):
    EntryType = apps.get_model("wiki", "EntryType")
    for name, slug, labels in STARTING_TYPES:
        EntryType.objects.get_or_create(
            slug=slug, defaults={"name": name, "suggested_labels": labels}
        )


def unseed(apps, schema_editor):
    EntryType = apps.get_model("wiki", "EntryType")
    # Types still used by entries are protected and stay.
    EntryType.objects.filter(
        slug__in=[slug for _, slug, _ in STARTING_TYPES], entries__isnull=True
    ).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("wiki", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(seed, unseed),
    ]
