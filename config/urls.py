from django.contrib import admin
from django.urls import include, path

from accounts.views import HomeView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("accounts.urls")),
    # Placeholder home page; the wiki app's browse page replaces it later.
    path("", HomeView.as_view(), name="home"),
    path("", include("wiki.urls")),
]
