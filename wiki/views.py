from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.generic import CreateView, DetailView, UpdateView, View

from accounts.mixins import TierRequiredMixin
from accounts.models import Tier, User
from accounts.permissions import can_delete_entry, can_edit_entry, can_manage_authors

from .forms import EntryEditForm, EntryForm
from .models import Entry, EntryType
from .rendering import parse_infobox, render_body


class EntryDetailView(TierRequiredMixin, DetailView):
    """An entry's page.

    Any URL with the right ID but a missing or outdated slug redirects to the canonical one.
    """

    template_name = "wiki/entry_detail.html"
    context_object_name = "entry"

    def get_object(self, queryset=None):
        return get_object_or_404(
            Entry.objects.select_related("entry_type", "poster").prefetch_related("creators"),
            pk=self.kwargs["pk"],
        )

    def get(self, request, *args, **kwargs):
        self.object = self.get_object()
        if kwargs.get("slug") != self.object.slug:
            return redirect(self.object, permanent=True)
        context = self.get_context_data(object=self.object)
        return self.render_to_response(context)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["canonical_url"] = self.request.build_absolute_uri(self.object.get_absolute_url())
        body = render_body(self.object.body)
        context["body_html"] = body.html
        context["toc"] = body.toc
        context["infobox_rows"] = parse_infobox(self.object.infobox)
        # The infobox's first row: linked creators, then the free-text ones.
        creators = list(self.object.creators.all())
        count = len(creators) + bool(self.object.other_creators)
        context["creators"] = creators
        context["creator_label"] = "Creators" if count > 1 else "Creator"
        # Footer: edits after creation (revision 2 onwards), newest first; three shown.
        edits = list(self.object.revisions.filter(number__gt=1).select_related("editor"))
        context["edit_count"] = len(edits)
        context["recent_edits"] = edits[:3]
        context["older_edits"] = edits[3:]
        # Footer: the poster is shown first, then the other authors.
        context["authors"] = sorted(self.object.authors.all(), key=lambda a: a.username.lower())
        return context


class EntryFormMixin:
    """Shared by the create and edit pages, which use the same form and template."""

    form_class = EntryForm
    template_name = "wiki/entry_form.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Choosing a type pre-fills an empty infobox with its suggested labels (see app.js).
        context["infobox_templates"] = {
            str(entry_type.pk): entry_type.infobox_template()
            for entry_type in EntryType.objects.all()
        }
        return context

    def warn_about_same_name(self, entry):
        """A soft warning when other entries share this name. Never blocks the save:
        variants of a character may share a name."""
        others = (
            Entry.objects.filter(name__iexact=entry.name)
            .exclude(pk=entry.pk)
            .select_related("entry_type", "poster")
        )
        if others:
            described = "; ".join(
                f"a {other.entry_type} posted by {other.poster.username}" for other in others
            )
            messages.warning(
                self.request,
                f'Another entry is also named "{entry.name}" ({described}). '
                'You can add a parenthetical to tell them apart, such as "(Shadow Realm)".',
            )


class EntryCreateView(TierRequiredMixin, EntryFormMixin, CreateView):
    """Create a new entry. The current user becomes its poster."""

    required_tier = Tier.CONTRIBUTOR
    model = Entry

    def form_valid(self, form):
        form.instance.poster = self.request.user
        # The entry and its first revision are saved together, or not at all.
        with transaction.atomic():
            response = super().form_valid(form)
            self.object.save_revision(editor=self.request.user)
        messages.success(self.request, "Entry saved.")
        self.warn_about_same_name(self.object)
        return response


class EntryUpdateView(TierRequiredMixin, EntryFormMixin, UpdateView):
    """Edit an entry: its poster, its authors (Scribe and above) or any Archivist."""

    required_tier = Tier.CONTRIBUTOR
    model = Entry  # The default manager: soft-deleted entries give a 404.
    form_class = EntryEditForm  # Refuses saves based on an outdated revision.

    def get_object(self, queryset=None):
        entry = super().get_object(queryset)
        if not can_edit_entry(self.request.user, entry):
            raise PermissionDenied(
                "Only this entry's poster, its authors (Scribe tier and above) "
                "and Archivists can edit it."
            )
        return entry

    def form_valid(self, form):
        # The changes and their revision are saved together, or not at all.
        # The authors list is not on this form, so it is kept and copied as it is.
        with transaction.atomic():
            response = super().form_valid(form)
            self.object.save_revision(editor=self.request.user)
        messages.success(self.request, "Entry saved.")
        # Only warn when the name changed, so saving an existing variant stays quiet.
        if "name" in form.changed_data:
            self.warn_about_same_name(self.object)
        return response


class EntryDeleteView(TierRequiredMixin, DetailView):
    """Delete an entry: its poster (Scribe and above) or any Archivist.

    GET shows a confirmation page; POST soft-deletes. The entry is only hidden, so the
    superuser can restore it in the admin.
    """

    required_tier = Tier.CONTRIBUTOR
    model = Entry  # The default manager: an already-deleted entry gives a 404.
    template_name = "wiki/entry_confirm_delete.html"
    context_object_name = "entry"

    def get_object(self, queryset=None):
        entry = super().get_object(queryset)
        if not can_delete_entry(self.request.user, entry):
            raise PermissionDenied(
                "Only this entry's poster (Scribe tier and above) and Archivists can delete it."
            )
        return entry

    def post(self, request, *args, **kwargs):
        entry = self.get_object()
        entry.soft_delete(request.user)
        messages.success(request, f'"{entry.name}" was deleted.')
        return redirect("home")


class ManageAuthorsMixin(TierRequiredMixin):
    """Shared by the author pages: only the poster (Scribe and above) or an Archivist."""

    required_tier = Tier.CONTRIBUTOR

    def get_entry(self):
        entry = get_object_or_404(Entry.objects.select_related("poster"), pk=self.kwargs["pk"])
        if not can_manage_authors(self.request.user, entry):
            raise PermissionDenied(
                "Only this entry's poster (Scribe tier and above) and Archivists "
                "can change its authors."
            )
        return entry


class EntryAuthorsView(ManageAuthorsMixin, View):
    """The manage-authors page. POST adds or removes one author.

    HTMX requests get the updated authors list back; others are redirected to the page.
    Every change is captured in a new revision.
    """

    template_name = "wiki/entry_authors.html"

    def get(self, request, pk):
        entry = self.get_entry()
        return render(request, self.template_name, {"entry": entry})

    def post(self, request, pk):
        entry = self.get_entry()
        action = request.POST.get("action")
        user_pk = request.POST.get("user", "")
        if action == "add":
            member = entry.author_candidates().filter(pk=user_pk if user_pk.isdigit() else None)
            member = member.first()
            if member is None:
                messages.error(request, "That member can't be added as an author.")
            else:
                with transaction.atomic():
                    entry.authors.add(member)
                    entry.save_revision(editor=request.user)
                messages.success(request, f"{member.username} added as an author.")
        elif action == "remove":
            member = entry.authors.filter(pk=user_pk if user_pk.isdigit() else None).first()
            if member is None:
                messages.error(request, "That member is not an author of this entry.")
            else:
                with transaction.atomic():
                    entry.authors.remove(member)
                    entry.save_revision(editor=request.user)
                messages.success(request, f"{member.username} removed from the authors.")
        else:
            messages.error(request, "Unknown action.")

        if request.headers.get("HX-Request") != "true":
            return redirect("wiki:entry_authors", pk=entry.pk)
        return render(request, "wiki/partials/authors_response.html", {"entry": entry})


class AuthorSearchView(ManageAuthorsMixin, View):
    """HTMX search-as-you-type: members matching the typed name who can be added."""

    def get(self, request, pk):
        entry = self.get_entry()
        query = request.GET.get("q", "").strip()
        candidates = User.objects.none()
        if query:
            candidates = (
                entry.author_candidates()
                .filter(username__icontains=query)
                .order_by("username")[:10]
            )
        return render(
            request,
            "wiki/partials/author_results.html",
            {"entry": entry, "candidates": candidates, "query": query},
        )
