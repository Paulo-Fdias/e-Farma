from django.db import models
from django.contrib.auth.models import AbstractUser


class CustomUser(AbstractUser):

    CARGO_CHOICES = [
        ('FARMACEUTICO', 'Farmacêutico'),
        ('GERENTE', 'Gerente'),
        ('CAIXA', 'Caixa'),
    ]

    cargo = models.CharField(
        max_length=15,
        choices=CARGO_CHOICES,
        verbose_name="Cargo",
        blank=True,
        null=True
    )
    cpf = models.CharField(
        max_length=14,
        unique=True,
        verbose_name="CPF",
        help_text="Formato: 123.456.789-00",
        blank=True,
        null=True
    )