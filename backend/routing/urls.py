from django.urls import path

from routing import views

urlpatterns = [
    path("health/", views.health, name="health"),
    path("places/", views.places, name="places"),
    path("trips/plan/", views.trip_plan, name="trip-plan"),
    path("trips/heatmap/", views.trip_heatmap, name="trip-heatmap"),
]
