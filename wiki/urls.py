from django.urls import path

from . import views

app_name = "wiki"

urlpatterns = [
    path("entries/new/", views.EntryCreateView.as_view(), name="entry_create"),
    # entries/<pk>/ and entries/<pk>/<outdated-slug>/ redirect to the canonical URL.
    path("entries/<int:pk>/", views.EntryDetailView.as_view(), name="entry_redirect"),
    path("entries/<int:pk>/edit/", views.EntryUpdateView.as_view(), name="entry_edit"),
    path("entries/<int:pk>/delete/", views.EntryDeleteView.as_view(), name="entry_delete"),
    path("entries/<int:pk>/authors/", views.EntryAuthorsView.as_view(), name="entry_authors"),
    path(
        "entries/<int:pk>/authors/search/",
        views.AuthorSearchView.as_view(),
        name="entry_author_search",
    ),
    path("types/", views.EntryTypeListView.as_view(), name="entry_type_list"),
    path("types/new/", views.EntryTypeCreateView.as_view(), name="entry_type_create"),
    path("types/<slug:slug>/edit/", views.EntryTypeUpdateView.as_view(), name="entry_type_edit"),
    path(
        "types/<slug:slug>/delete/", views.EntryTypeDeleteView.as_view(), name="entry_type_delete"
    ),
    path("entries/<int:pk>/<slug:slug>/", views.EntryDetailView.as_view(), name="entry_detail"),
]
