from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect

from .models import Tier


class TierRequiredMixin(LoginRequiredMixin):
    """Require a minimum tier for a view.

    Anonymous visitors go to the login page, Travelers go to the pending page,
    and anyone else below the required tier gets a 403.
    """

    required_tier = Tier.VIEWER

    def dispatch(self, request, *args, **kwargs):
        user = request.user
        if not user.is_authenticated:
            return self.handle_no_permission()
        if user.effective_tier == Tier.PENDING:
            return redirect("accounts:pending")
        if not user.has_tier(self.required_tier):
            # The themed 403 page shows this message, naming the tier that is needed.
            required = Tier(self.required_tier).label
            raise PermissionDenied(
                f"This page is for members of the {required} tier and above. "
                f"Your tier is {user.effective_tier.label}."
            )
        return super().dispatch(request, *args, **kwargs)
