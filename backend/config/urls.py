from django.urls import path
from planner.views import AnalysisView, ConfigView, PlacesView

urlpatterns = [
    path("api/config/", ConfigView.as_view()),
    path("api/places/", PlacesView.as_view()),
    path("api/route-analyses/", AnalysisView.as_view()),
]
