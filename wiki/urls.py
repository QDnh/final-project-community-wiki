from django.urls import path

from . import views

app_name = "wiki"

urlpatterns = [
    # entries/<pk>/ and entries/<pk>/<outdated-slug>/ redirect to the canonical URL.
    path("entries/<int:pk>/", views.EntryDetailView.as_view(), name="entry_redirect"),
    path("entries/<int:pk>/<slug:slug>/", views.EntryDetailView.as_view(), name="entry_detail"),
]
