"""
Views da API para busca de instrutores por proximidade.
"""

from django.contrib.gis.db.models.functions import Distance
from django.contrib.gis.geos import Point
from django.contrib.gis.measure import D
from rest_framework import status
from rest_framework.generics import ListAPIView
from rest_framework.response import Response

from .models import CNHCategory, InstructorProfile
from .serializers import InstructorProfileSerializer


class InstructorDistanceAPIView(ListAPIView):
    """
    API para buscar instrutores por proximidade geográfica.
    Retorna GeoJSON (FeatureCollection) com instrutores verificados no raio informado.

    Query params:
        lat (float): Latitude do ponto de busca (obrigatório)
        lon (float): Longitude do ponto de busca (obrigatório)
        radius (float): Raio em km (obrigatório)
        cnh_category (str, opcional): Filtrar por categoria CNH (A, B, AB)
    """

    serializer_class = InstructorProfileSerializer

    def get_queryset(self):
        lat = self.request.query_params.get("lat")
        lon = self.request.query_params.get("lon")
        radius = self.request.query_params.get("radius")
        cnh_category = self.request.query_params.get("cnh_category")

        try:
            lat_f = float(lat)
            lon_f = float(lon)
            radius_f = float(radius)
        except (TypeError, ValueError):
            return InstructorProfile.objects.none()

        if not (-90 <= lat_f <= 90):
            return InstructorProfile.objects.none()
        if not (-180 <= lon_f <= 180):
            return InstructorProfile.objects.none()
        if radius_f <= 0 or radius_f > 500:
            return InstructorProfile.objects.none()

        try:
            point = Point(lon_f, lat_f, srid=4326)
        except (TypeError, ValueError):
            return InstructorProfile.objects.none()

        queryset = (
            InstructorProfile.objects.filter(
                is_verified=True,
                location__isnull=False,
                location__distance_lte=(point, D(km=radius_f)),
            )
            .annotate(distance=Distance("location", point))
            .order_by("distance")
        )

        if cnh_category and cnh_category.upper() in [c[0] for c in CNHCategory.choices]:
            queryset = queryset.filter(cnh_category=cnh_category.upper())

        return queryset.select_related("user")

    def list(self, request, *args, **kwargs):
        lat = request.query_params.get("lat")
        lon = request.query_params.get("lon")
        radius = request.query_params.get("radius")

        if not all([lat, lon, radius]):
            return Response(
                {
                    "error": "Parâmetros obrigatórios: lat, lon e radius (em km)",
                    "example": "?lat=-23.5505&lon=-46.6333&radius=10",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            lat_f = float(lat)
            lon_f = float(lon)
            radius_f = float(radius)
        except (TypeError, ValueError):
            return Response(
                {"error": "lat, lon e radius devem ser números válidos"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not (-90 <= lat_f <= 90):
            return Response(
                {"error": "Latitude deve estar entre -90 e 90"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if not (-180 <= lon_f <= 180):
            return Response(
                {"error": "Longitude deve estar entre -180 e 180"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if radius_f <= 0 or radius_f > 500:
            return Response(
                {"error": "Radius deve estar entre 0 e 500 km"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            Point(lon_f, lat_f, srid=4326)
        except (TypeError, ValueError) as e:
            return Response(
                {"error": f"Coordenadas inválidas: {str(e)}"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return super().list(request, *args, **kwargs)
