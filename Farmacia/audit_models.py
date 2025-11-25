from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
import json

User = get_user_model()


class AuditLog(models.Model):
    """
    Modelo para registrar todas as operações de auditoria do sistema
    """
    
    ACTION_CHOICES = [
        ('CREATE', 'Criação'),
        ('UPDATE', 'Atualização'),
        ('DELETE', 'Exclusão'),
        ('VIEW', 'Visualização'),
        ('LOGIN', 'Login'),
        ('LOGOUT', 'Logout'),
        ('ACCESS_DENIED', 'Acesso Negado'),
    ]
    
    ENTITY_CHOICES = [
        ('MEDICAMENTO', 'Medicamento'),
        ('CLIENTE', 'Cliente'),
        ('PEDIDO', 'Pedido'),
        ('USUARIO', 'Usuário'),
        ('RELATORIO', 'Relatório'),
        ('SISTEMA', 'Sistema'),
    ]
    
    CRITICALITY_CHOICES = [
        ('LOW', 'Baixa'),
        ('MEDIUM', 'Média'),
        ('HIGH', 'Alta'),
        ('CRITICAL', 'Crítica'),
    ]
    
    # Informações básicas da operação
    timestamp = models.DateTimeField(
        default=timezone.now,
        verbose_name="Data/Hora",
        help_text="Momento da operação"
    )
    
    user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Usuário",
        help_text="Usuário responsável pela operação"
    )
    
    action = models.CharField(
        max_length=20,
        choices=ACTION_CHOICES,
        verbose_name="Ação",
        help_text="Tipo de ação realizada"
    )
    
    entity = models.CharField(
        max_length=20,
        choices=ENTITY_CHOICES,
        verbose_name="Entidade",
        help_text="Tipo de objeto afetado"
    )
    
    entity_id = models.CharField(
        max_length=50,
        null=True,
        blank=True,
        verbose_name="ID da Entidade",
        help_text="Identificador do objeto afetado"
    )
    
    entity_name = models.CharField(
        max_length=255,
        null=True,
        blank=True,
        verbose_name="Nome da Entidade",
        help_text="Nome/descrição do objeto afetado"
    )
    
    # Detalhes da operação
    description = models.TextField(
        verbose_name="Descrição",
        help_text="Descrição detalhada da operação"
    )
    
    criticality = models.CharField(
        max_length=10,
        choices=CRITICALITY_CHOICES,
        default='MEDIUM',
        verbose_name="Criticidade",
        help_text="Nível de criticidade da operação"
    )
    
    # Dados técnicos
    ip_address = models.GenericIPAddressField(
        null=True,
        blank=True,
        verbose_name="Endereço IP",
        help_text="IP de origem da operação"
    )
    
    user_agent = models.TextField(
        null=True,
        blank=True,
        verbose_name="User Agent",
        help_text="Informações do navegador/cliente"
    )
    
    # Dados antes e depois (para operações de UPDATE)
    previous_values = models.JSONField(
        null=True,
        blank=True,
        verbose_name="Valores Anteriores",
        help_text="Estado anterior do objeto (para atualizações)"
    )
    
    new_values = models.JSONField(
        null=True,
        blank=True,
        verbose_name="Novos Valores",
        help_text="Novo estado do objeto (para criações/atualizações)"
    )
    
    # Metadados adicionais
    success = models.BooleanField(
        default=True,
        verbose_name="Sucesso",
        help_text="Se a operação foi bem-sucedida"
    )
    
    error_message = models.TextField(
        null=True,
        blank=True,
        verbose_name="Mensagem de Erro",
        help_text="Detalhes do erro (se houver)"
    )
    
    session_key = models.CharField(
        max_length=40,
        null=True,
        blank=True,
        verbose_name="Chave da Sessão",
        help_text="Identificador da sessão do usuário"
    )
    
    class Meta:
        verbose_name = "Log de Auditoria"
        verbose_name_plural = "Logs de Auditoria"
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['timestamp']),
            models.Index(fields=['user']),
            models.Index(fields=['action']),
            models.Index(fields=['entity']),
            models.Index(fields=['criticality']),
        ]
    
    def __str__(self):
        user_str = self.user.username if self.user else "Sistema"
        return f"{self.timestamp.strftime('%d/%m/%Y %H:%M')} - {user_str} - {self.get_action_display()} {self.get_entity_display()}"
    
    def get_formatted_timestamp(self):
        """Retorna timestamp formatado para exibição"""
        return self.timestamp.strftime('%d/%m/%Y às %H:%M:%S')
    
    def get_criticality_color(self):
        """Retorna cor para exibição baseada na criticidade"""
        colors = {
            'LOW': '#28a745',      # Verde
            'MEDIUM': '#ffc107',   # Amarelo
            'HIGH': '#fd7e14',     # Laranja
            'CRITICAL': '#dc3545', # Vermelho
        }
        return colors.get(self.criticality, '#6c757d')
    
    def get_action_icon(self):
        """Retorna ícone FontAwesome baseado na ação"""
        icons = {
            'CREATE': 'fas fa-plus-circle',
            'UPDATE': 'fas fa-edit',
            'DELETE': 'fas fa-trash-alt',
            'VIEW': 'fas fa-eye',
            'LOGIN': 'fas fa-sign-in-alt',
            'LOGOUT': 'fas fa-sign-out-alt',
            'ACCESS_DENIED': 'fas fa-ban',
        }
        return icons.get(self.action, 'fas fa-info-circle')
    
    @classmethod
    def log_operation(cls, user, action, entity, description, **kwargs):
        """
        Método helper para criar logs de auditoria facilmente
        """
        return cls.objects.create(
            user=user,
            action=action,
            entity=entity,
            description=description,
            **kwargs
        )