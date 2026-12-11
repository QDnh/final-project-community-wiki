from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models.functions import Lower
from django.http import HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.views.generic import CreateView, TemplateView, View

from .forms import SignUpForm
from .mixins import TierRequiredMixin
from .models import Tier, User
from .services import change_tier


class SignUpView(CreateView):
    """Create a new account. New accounts start as Travelers and are signed in."""

    form_class = SignUpForm
    template_name = "accounts/signup.html"
    success_url = reverse_lazy("accounts:pending")

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect("home")
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        response = super().form_valid(form)
        login(self.request, self.object, backend="django.contrib.auth.backends.ModelBackend")
        return response


class PendingView(LoginRequiredMixin, TemplateView):
    """The "awaiting approval" page shown to Travelers."""

    template_name = "accounts/pending.html"

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated and request.user.effective_tier != Tier.PENDING:
            return redirect("home")
        return super().dispatch(request, *args, **kwargs)


class HomeView(TierRequiredMixin, TemplateView):
    """Placeholder home page until browsing is built."""

    template_name = "home.html"


class UserListView(TierRequiredMixin, TemplateView):
    """Archivist page: pending Travelers first, then every other member."""

    required_tier = Tier.MODERATOR
    template_name = "accounts/user_list.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        pending = User.objects.pending_travelers().order_by(Lower("username"))
        context["pending_users"] = pending
        context["members"] = (
            User.objects.filter(is_active=True).exclude(pk__in=pending).order_by(Lower("username"))
        )
        context["tier_choices"] = Tier.choices
        return context


class UserTierView(TierRequiredMixin, View):
    """Change one member's tier. HTMX requests get the updated table row back."""

    required_tier = Tier.MODERATOR

    def post(self, request, pk):
        target = get_object_or_404(User, pk=pk, is_active=True)
        try:
            new_tier = Tier(int(request.POST.get("tier", "")))
        except ValueError:
            return HttpResponseBadRequest("Unknown tier.")

        old_tier = Tier(target.tier)
        change_tier(request.user, target, new_tier)  # Raises PermissionDenied (403) if refused.

        if new_tier == old_tier:
            messages.info(request, f"{target.username} is already a {new_tier.label}.")
        elif old_tier == Tier.PENDING and new_tier in (Tier.VIEWER, Tier.CONTRIBUTOR):
            messages.success(request, f"{target.username} approved as {new_tier.label}.")
        else:
            messages.success(
                request,
                f"{target.username} changed from {old_tier.label} to {new_tier.label}.",
            )

        if request.headers.get("HX-Request") != "true":
            return redirect("accounts:user_list")
        return render(
            request,
            "accounts/partials/user_tier_response.html",
            {"member": target, "tier_choices": Tier.choices},
        )
