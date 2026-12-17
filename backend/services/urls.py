"""URL routes for the service catalogue JSON API."""

from django.urls import path

from services import api, views

app_name = "services_api"

urlpatterns = [
    path("", api.service_list, name="service-list"),
    # Registered before the slug route so "talent-requests" is not treated as
    # a service slug.
    path(
        "talent-requests/",
        views.TalentRequestCreateView.as_view(),
        name="talent-request-create",
    ),
    path("<slug:slug>/", api.service_detail, name="service-detail"),
]
