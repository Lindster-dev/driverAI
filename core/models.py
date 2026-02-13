"""
Modelos para aplicativo de conexão entre instrutores de direção e alunos.
Utiliza django.contrib.gis para suporte a geolocalização (PostGIS).
"""

import uuid
from decimal import Decimal

from django.contrib.auth.models import AbstractUser
from django.contrib.gis.db import models
from django.core.validators import MaxValueValidator, MinValueValidator


# =============================================================================
# Choices e Enums
# =============================================================================


class UserType(models.TextChoices):
    """Tipo de usuário no sistema."""

    STUDENT = "STUDENT", "Aluno"
    INSTRUCTOR = "INSTRUCTOR", "Instrutor"


class CNHCategory(models.TextChoices):
    """Categorias da CNH (Carteira Nacional de Habilitação)."""

    A = "A", "Categoria A"
    B = "B", "Categoria B"
    AB = "AB", "Categoria AB"


class DayOfWeek(models.IntegerChoices):
    """Dias da semana para disponibilidade."""

    MONDAY = 0, "Segunda-feira"
    TUESDAY = 1, "Terça-feira"
    WEDNESDAY = 2, "Quarta-feira"
    THURSDAY = 3, "Quinta-feira"
    FRIDAY = 4, "Sexta-feira"
    SATURDAY = 5, "Sábado"
    SUNDAY = 6, "Domingo"


class LessonStatus(models.TextChoices):
    """Status da aula."""

    PENDING = "PENDING", "Pendente"
    CONFIRMED = "CONFIRMED", "Confirmada"
    COMPLETED = "COMPLETED", "Concluída"
    CANCELLED = "CANCELLED", "Cancelada"


class TransactionStatus(models.TextChoices):
    """Status da transação."""

    PAID = "PAID", "Paga"
    REFUNDED = "REFUNDED", "Reembolsada"
    FAILED = "FAILED", "Falhou"


# =============================================================================
# Modelos Principais
# =============================================================================


class User(AbstractUser):
    """
    Usuário customizado com email como username.
    Suporta alunos e instrutores.
    """

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    username = None  # Desabilita username padrão
    email = models.EmailField("E-mail", unique=True)
    user_type = models.CharField(
        "Tipo de usuário",
        max_length=10,
        choices=UserType.choices,
    )
    phone = models.CharField("Telefone", max_length=20, blank=True)
    avatar = models.ImageField(
        "Avatar",
        upload_to="avatars/%Y/%m/",
        blank=True,
        null=True,
    )

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["first_name", "last_name", "user_type"]

    class Meta:
        db_table = "core_user"
        verbose_name = "Usuário"
        verbose_name_plural = "Usuários"

    def __str__(self) -> str:
        return f"{self.get_full_name()} ({self.email})"


class InstructorProfile(models.Model):
    """
    Perfil do instrutor de direção.
    Relacionamento 1:1 com User.
    """

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="instructor_profile",
        limit_choices_to={"user_type": UserType.INSTRUCTOR},
    )
    bio = models.TextField("Biografia", blank=True)
    cnh_category = models.CharField(
        "Categoria CNH",
        max_length=2,
        choices=CNHCategory.choices,
    )
    hourly_rate = models.DecimalField(
        "Taxa por hora (R$)",
        max_digits=10,
        decimal_places=2,
        default=Decimal("0.00"),
    )
    is_verified = models.BooleanField("Verificado", default=False)
    location = models.PointField(
        "Localização",
        geography=True,
        null=True,
        blank=True,
        help_text="Coordenadas do instrutor (PostGIS)",
    )
    rating_avg = models.FloatField(
        "Média de avaliações",
        default=0.0,
        validators=[MinValueValidator(0.0), MaxValueValidator(5.0)],
    )

    class Meta:
        db_table = "core_instructor_profile"
        verbose_name = "Perfil do Instrutor"
        verbose_name_plural = "Perfis dos Instrutores"
        indexes = [
            models.Index(fields=["location"]),
        ]

    def __str__(self) -> str:
        return f"Perfil de {self.user}"


class InstructorAvailability(models.Model):
    """
    Disponibilidade horária do instrutor por dia da semana.
    """

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    instructor = models.ForeignKey(
        InstructorProfile,
        on_delete=models.CASCADE,
        related_name="availabilities",
    )
    day_of_week = models.PositiveSmallIntegerField(
        "Dia da semana",
        choices=DayOfWeek.choices,
    )
    start_time = models.TimeField("Horário de início")
    end_time = models.TimeField("Horário de término")

    class Meta:
        db_table = "core_instructor_availability"
        verbose_name = "Disponibilidade do Instrutor"
        verbose_name_plural = "Disponibilidades dos Instrutores"
        constraints = [
            models.UniqueConstraint(
                fields=["instructor", "day_of_week"],
                name="unique_instructor_day",
            ),
        ]

    def __str__(self) -> str:
        day_name = self.get_day_of_week_display()
        return f"{self.instructor} - {day_name} ({self.start_time}-{self.end_time})"


class Lesson(models.Model):
    """
    Aula de direção agendada entre aluno e instrutor.
    """

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    student = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="lessons_as_student",
        limit_choices_to={"user_type": UserType.STUDENT},
    )
    instructor = models.ForeignKey(
        InstructorProfile,
        on_delete=models.CASCADE,
        related_name="lessons",
    )
    scheduled_at = models.DateTimeField("Data e hora agendada")
    status = models.CharField(
        "Status",
        max_length=10,
        choices=LessonStatus.choices,
        default=LessonStatus.PENDING,
    )
    price_at_booking = models.DecimalField(
        "Preço no momento da reserva (R$)",
        max_digits=10,
        decimal_places=2,
    )
    pickup_address = models.CharField(
        "Endereço de embarque",
        max_length=255,
    )

    class Meta:
        db_table = "core_lesson"
        verbose_name = "Aula"
        verbose_name_plural = "Aulas"
        indexes = [
            models.Index(fields=["status"]),
            models.Index(fields=["scheduled_at"]),
        ]

    def __str__(self) -> str:
        return f"Aula {self.student} com {self.instructor} em {self.scheduled_at}"


class Review(models.Model):
    """
    Avaliação da aula (1:1 com Lesson).
    """

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    lesson = models.OneToOneField(
        Lesson,
        on_delete=models.CASCADE,
        related_name="review",
    )
    rating = models.PositiveSmallIntegerField(
        "Nota (1-5)",
        validators=[MinValueValidator(1), MaxValueValidator(5)],
    )
    comment = models.TextField("Comentário", blank=True)

    class Meta:
        db_table = "core_review"
        verbose_name = "Avaliação"
        verbose_name_plural = "Avaliações"

    def __str__(self) -> str:
        return f"Avaliação {self.rating}/5 - Aula {self.lesson_id}"


class Transaction(models.Model):
    """
    Transação financeira relacionada a uma aula.
    Uma aula pode ter múltiplas transações (ex: pagamento e reembolso).
    """

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    lesson = models.ForeignKey(
        Lesson,
        on_delete=models.CASCADE,
        related_name="transactions",
    )
    gateway_id = models.CharField(
        "ID do gateway de pagamento",
        max_length=255,
    )
    amount = models.DecimalField(
        "Valor (R$)",
        max_digits=10,
        decimal_places=2,
    )
    status = models.CharField(
        "Status",
        max_length=10,
        choices=TransactionStatus.choices,
    )

    class Meta:
        db_table = "core_transaction"
        verbose_name = "Transação"
        verbose_name_plural = "Transações"
        indexes = [
            models.Index(fields=["status"]),
        ]

    def __str__(self) -> str:
        return f"Transação {self.gateway_id} - {self.status} - R$ {self.amount}"
