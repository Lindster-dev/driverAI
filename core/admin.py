from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import (
    InstructorAvailability,
    InstructorProfile,
    Lesson,
    Review,
    Transaction,
    User,
)


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """Admin customizado para o modelo User."""

    list_display = ("email", "first_name", "last_name", "user_type", "is_active")
    list_filter = ("user_type", "is_active", "is_staff")
    search_fields = ("email", "first_name", "last_name")
    ordering = ("email",)

    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("Informações Pessoais", {"fields": ("first_name", "last_name", "phone", "avatar")}),
        ("Tipo", {"fields": ("user_type",)}),
        ("Permissões", {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")}),
        ("Datas Importantes", {"fields": ("last_login", "date_joined")}),
    )

    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": ("email", "first_name", "last_name", "user_type", "password1", "password2"),
            },
        ),
    )


@admin.register(InstructorProfile)
class InstructorProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "cnh_category", "hourly_rate", "is_verified", "rating_avg")
    list_filter = ("cnh_category", "is_verified")


@admin.register(InstructorAvailability)
class InstructorAvailabilityAdmin(admin.ModelAdmin):
    list_display = ("instructor", "day_of_week", "start_time", "end_time")
    list_filter = ("day_of_week",)


@admin.register(Lesson)
class LessonAdmin(admin.ModelAdmin):
    list_display = ("student", "instructor", "scheduled_at", "status", "price_at_booking")
    list_filter = ("status",)
    search_fields = ("student__email", "instructor__user__email")


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ("lesson", "rating", "comment")
    list_filter = ("rating",)


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ("lesson", "gateway_id", "amount", "status")
    list_filter = ("status",)
