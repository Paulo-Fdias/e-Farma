from django.db import models
from django.contrib.auth.models import AbstractUser


class CustomUser(AbstractUser):

    PERFIL_CHOICES = [
        ('GERENTE', 'Gerente'),
        ('BALCONISTA', 'Balconista'),
    ]

    perfil = models.CharField(
        max_length=15,
        choices=PERFIL_CHOICES,
        verbose_name="Perfil de Acesso",
        default='BALCONISTA',
        help_text="Define o nível de acesso do usuário no sistema"
    )
    cpf = models.CharField(
        max_length=14,
        unique=True,
        verbose_name="CPF",
        help_text="Formato: 123.456.789-00",
        blank=True,
        null=True
    )

    def is_gerente(self):
        """Verifica se o usuário tem perfil de gerente"""
        return self.perfil == 'GERENTE'
    
    def is_balconista(self):
        """Verifica se o usuário tem perfil de balconista"""
        return self.perfil == 'BALCONISTA'
    
    class Meta:
        permissions = [
            ('can_manage_users', 'Pode gerenciar usuários'),
            ('can_view_reports', 'Pode visualizar relatórios'),
            ('can_manage_stock', 'Pode gerenciar estoque'),
            ('can_register_deliveries', 'Pode registrar entregas'),
            ('can_consult_data', 'Pode consultar dados'),
        ]