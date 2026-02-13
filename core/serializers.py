"""
Serializers para a API de instrutores.
Utiliza GeoFeatureModelSerializer para retorno em formato GeoJSON.
"""

from typing import Optional

from rest_framework import serializers

from rest_framework_gis.serializers import GeoFeatureModelSerializer

from .models import InstructorProfile, User


class UserSerializer(serializers.ModelSerializer):
    """Serializer para dados básicos do usuário (nome e avatar)."""

    full_name = serializers.SerializerMethodField()
    avatar_url = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ("id", "full_name", "avatar_url")

    def get_full_name(self, obj: User) -> str:
        return obj.get_full_name() or obj.email

    def get_avatar_url(self, obj: User) -> Optional[str]:
        if obj.avatar:
            request = self.context.get("request")
            if request:
                return request.build_absolute_uri(obj.avatar.url)
            return obj.avatar.url
        return None


class InstructorProfileSerializer(GeoFeatureModelSerializer):
    """
    Serializer GeoJSON para InstructorProfile.
    Retorna FeatureCollection com geometry (Point) e properties.
    """

    user = UserSerializer(read_only=True)
    distance_km = serializers.SerializerMethodField()

    class Meta:
        model = InstructorProfile
        geo_field = "location"
        fields = (
            "id",
            "user",
            "bio",
            "cnh_category",
            "hourly_rate",
            "is_verified",
            "rating_avg",
            "distance_km",
        )

    def get_distance_km(self, obj: InstructorProfile) -> Optional[float]:
        """Retorna a distância em km (anotada na view)."""
        distance = getattr(obj, "distance", None)
        if distance is not None:
            return round(distance.km, 2)
        return None
