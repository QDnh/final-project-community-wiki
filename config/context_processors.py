from django.conf import settings


def site_name(request):
    """Make the configured site name available to every template."""
    return {"SITE_NAME": settings.SITE_NAME}
