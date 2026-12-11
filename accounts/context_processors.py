from .models import Tier, User


def pending_count(request):
    """Number of Travelers waiting for approval, for the Archivist navbar badge."""
    user = getattr(request, "user", None)
    if user is None or not user.is_authenticated or not user.has_tier(Tier.MODERATOR):
        return {}
    return {"pending_count": User.objects.pending_travelers().count()}
