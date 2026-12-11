from django.contrib.auth import login
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.views.generic import CreateView, TemplateView

from .forms import SignUpForm
from .mixins import TierRequiredMixin
from .models import Tier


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
