from django.contrib import messages
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect
from django.views.generic import CreateView, DetailView

from accounts.mixins import TierRequiredMixin
from accounts.models import Tier

from .forms import EntryForm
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
        return context


class EntryCreateView(TierRequiredMixin, CreateView):
    """Create a new entry. The current user becomes its poster."""

    required_tier = Tier.CONTRIBUTOR
    model = Entry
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

    def form_valid(self, form):
        form.instance.poster = self.request.user
        # The entry and its first revision are saved together, or not at all.
        with transaction.atomic():
            response = super().form_valid(form)
            self.object.save_revision(editor=self.request.user)
        messages.success(self.request, "Entry saved.")
        return response
