from django.shortcuts import get_object_or_404, redirect
from django.views.generic import DetailView

from accounts.mixins import TierRequiredMixin

from .models import Entry


class EntryDetailView(TierRequiredMixin, DetailView):
    """An entry's page.

    Any URL with the right ID but a missing or outdated slug redirects to the canonical one.
    """

    template_name = "wiki/entry_detail.html"
    context_object_name = "entry"

    def get_object(self, queryset=None):
        return get_object_or_404(
            Entry.objects.select_related("entry_type", "poster"), pk=self.kwargs["pk"]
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
        return context
