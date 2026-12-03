from django.urls import path

from . import dispatch_views

app_name = "logistics"

urlpatterns = [
    path("dispatch/offers/", dispatch_views.mission_offer_create, name="mission_offer_create"),
    path(
        "dispatch/offers/<uuid:offer_reference>/accept/",
        dispatch_views.mission_offer_accept,
        name="mission_offer_accept",
    ),
]
