from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from wiki.views import EntryListView

urlpatterns = [
    # Uploaded images, served by Django during development only (empty when DEBUG is off).
    *static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT),
    path("admin/", admin.site.urls),
    path("accounts/", include("accounts.urls")),
    # The browse and search page. Named "home" because every "back to the archive" link uses it.
    path("", EntryListView.as_view(), name="home"),
    path("", include("wiki.urls")),
]
