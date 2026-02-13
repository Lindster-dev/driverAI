"""
URLs da API do app core.
"""

from django.urls import path

from . import views

app_name = "core"

urlpatterns = [
    path(
        "api/v1/instructors/search/",
        views.InstructorDistanceAPIView.as_view(),
        name="instructor-search",
    ),
]
