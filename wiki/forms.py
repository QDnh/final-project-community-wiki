from django import forms
from django.db.models import Q

from accounts.models import Tier, User

from .images import size_limit_text
from .models import Entry, EntryType


class ImageInput(forms.ClearableFileInput):
    """The image picker, with the current file and its remove checkbox on one row."""

    template_name = "wiki/widgets/image_input.html"
    initial_text = "Current image"
    input_text = "Replace with"
    clear_checkbox_label = "Remove image"


class CreatorRequiredMixin:
    """Every entry needs attribution: a linked member, free text, or both.

    Shared by the app's entry form and the admin's, so the rule holds everywhere.
    The check lives in a form because a model cannot see its many-to-many fields
    before it is saved.
    """

    def clean(self):
        cleaned_data = super().clean()
        if not cleaned_data.get("creators") and not cleaned_data.get("other_creators"):
            self.add_error(
                "creators",
                "Give at least one creator: pick a member here or fill in Other creators.",
            )
        return cleaned_data


class EntryForm(CreatorRequiredMixin, forms.ModelForm):
    """Create (and later edit) an entry. The poster is set by the view, never by the form."""

    class Meta:
        model = Entry
        fields = (
            "name",
            "entry_type",
            "summary",
            "image",
            "body",
            "infobox",
            "creators",
            "other_creators",
        )
        labels = {
            "creators": "Creators (members)",
            "other_creators": "Other creators",
        }
        help_texts = {
            "summary": "One or two plain sentences shown under the name and on result cards.",
            "body": "Markdown. Use ## headings to build the table of contents.",
            "infobox": "One fact per line, written as Label: value. Lines without a label "
            "appear as notes; labels left empty are hidden. Values can contain links.",
            "creators": "Members who invented this part of the universe. "
            "Hold Ctrl (or Cmd) to pick more than one.",
            "other_creators": 'Creators who are not members, or "the community".',
        }
        widgets = {
            "summary": forms.Textarea(attrs={"rows": 2}),
            "body": forms.Textarea(attrs={"rows": 14}),
            "infobox": forms.Textarea(attrs={"rows": 5}),
            "creators": forms.SelectMultiple(attrs={"size": 6}),
            "image": ImageInput(attrs={"accept": "image/jpeg,image/png,image/webp,image/gif"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["image"].help_text = (
            f"Optional. A JPG, PNG, WebP or GIF up to {size_limit_text()}. "
            "Without one, the entry shows its type's icon."
        )
        # Creators are picked from approved, active members. When editing, the entry's
        # current creators stay on the list even if their accounts were deleted since,
        # so saving never drops their credit.
        approved = Q(is_active=True) & ~Q(tier=Tier.PENDING, is_superuser=False)
        current = Q(pk__in=self.instance.creators.all()) if self.instance.pk else Q(pk=None)
        creators = self.fields["creators"]
        creators.queryset = User.objects.filter(approved | current).order_by("username")
        creators.label_from_instance = lambda member: (
            member.username if member.is_active else f"{member} (former member)"
        )
        # DaisyUI styling for each widget.
        for field in self.fields.values():
            widget = field.widget
            if isinstance(widget, forms.ClearableFileInput):
                css = "file-input w-full"
            elif isinstance(widget, forms.SelectMultiple | forms.Textarea):
                css = "textarea w-full"
            elif isinstance(widget, forms.Select):
                css = "select w-full"
            else:
                css = "input w-full"
            widget.attrs["class"] = css

    def add_error(self, field, error):
        # Fields with errors are also outlined in red.
        super().add_error(field, error)
        for name in self.errors:
            if name in self.fields:
                widget = self.fields[name].widget
                if "input-error" not in widget.attrs["class"]:
                    widget.attrs["class"] += " input-error"


class EntryEditForm(EntryForm):
    """The edit form. It remembers which revision the user started from, so a save
    made after someone else's is refused instead of silently overwriting it."""

    base_revision = forms.IntegerField(widget=forms.HiddenInput, required=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["base_revision"].initial = self.instance.current_revision_number()
        self.conflict_editors = []

    def clean(self):
        cleaned_data = super().clean()
        # A missing number counts as 0, so a doubtful save is refused rather than kept.
        base = cleaned_data.get("base_revision") or 0
        current = self.instance.current_revision_number()
        if base < current:
            newer = self.instance.revisions.filter(number__gt=base).select_related("editor")
            names = []
            for revision in newer.order_by("number"):
                name = revision.editor.username if revision.editor else "someone"
                if name not in names:
                    names.append(name)
            self.conflict_editors = names
            self.add_error(
                None,
                f"{' and '.join(names)} saved this entry while you were editing, so your "
                "changes were not saved. Your text is kept below. Open the latest version, "
                "copy its changes into your text where needed, then save again.",
            )
            # The form now counts as based on the latest revision, so the merged text can be
            # saved from it. Bound data can't be changed in place, so it is copied.
            self.data = self.data.copy()
            self.data[self.add_prefix("base_revision")] = current
        return cleaned_data


class EntryTypeForm(forms.ModelForm):
    """Add or edit an entry type. The slug is not on the form: it is set once, from the
    first name, and never changes."""

    class Meta:
        model = EntryType
        fields = ("name", "suggested_labels", "icon")
        widgets = {
            "suggested_labels": forms.Textarea(attrs={"rows": 5, "class": "textarea w-full"}),
            "icon": ImageInput(
                attrs={
                    "accept": "image/jpeg,image/png,image/webp,image/gif",
                    "class": "file-input w-full",
                }
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["name"].widget.attrs["class"] = "input w-full"
        self.fields["suggested_labels"].label = "Suggested infobox labels"
        self.fields["icon"].help_text = (
            f"Optional. A JPG, PNG, WebP or GIF up to {size_limit_text()}, shown for "
            "entries of this type that have no image of their own."
        )

    def clean_name(self):
        # "Faction" and "faction" would look like the same type, so both are refused.
        name = self.cleaned_data["name"].strip()
        taken = EntryType.objects.filter(name__iexact=name).exclude(pk=self.instance.pk)
        if taken.exists():
            raise forms.ValidationError(f'There is already an entry type named "{name}".')
        return name


class EntryAdminForm(CreatorRequiredMixin, forms.ModelForm):
    """The admin's entry form, with the same creator rule as the app."""

    class Meta:
        model = Entry
        fields = (
            "name",
            "entry_type",
            "summary",
            "image",
            "body",
            "infobox",
            "creators",
            "other_creators",
            "authors",
        )


class EntrySearchForm(forms.Form):
    """The browse page's filters, read from the query string. Every field is optional."""

    ROLE_CHOICES = [
        ("any", "Any role"),
        ("poster", "Poster"),
        ("author", "Author"),
        ("creator", "Creator"),
    ]
    SORT_CHOICES = [
        ("-edited", "Recently edited"),
        ("edited", "Least recently edited"),
        ("-created", "Newest"),
        ("created", "Oldest"),
    ]

    q = forms.CharField(required=False, label="Search")
    type = forms.ModelChoiceField(
        queryset=EntryType.objects.all(),
        to_field_name="slug",
        required=False,
        empty_label="All types",
    )
    user = forms.CharField(required=False, label="Username")
    role = forms.ChoiceField(choices=ROLE_CHOICES, required=False)
    sort = forms.ChoiceField(choices=SORT_CHOICES, required=False)
