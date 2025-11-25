from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
import uuid

User = get_user_model()


class NotificationManager(models.Manager):
    """Manager personalizado para notificações"""
    
    def unread(self):
        """Retorna apenas notificações não lidas"""
        return self.filter(is_read=False)
    
    def for_user(self, user):
        """Retorna notificações para um usuário específico ou para todos se for None"""
        if user and user.is_authenticated:
            return self.filter(
                models.Q(target_user=user) | 
                models.Q(target_user__isnull=True, target_role=user.perfil)
            )
        return self.none()
    
    def critical(self):
        """Retorna apenas notificações críticas"""
        return self.filter(priority='CRITICAL')
    
    def create_stock_alert(self, medicamento, current_stock, min_stock=10):
        """Cria alerta de estoque baixo"""
        return self.create(
            title="Estoque Baixo",
            message=f"O medicamento {medicamento.nome} está com estoque baixo: {current_stock} unidades (mínimo: {min_stock})",
            notification_type='STOCK_LOW',
            priority='HIGH',
            target_role='GERENTE',
            related_entity='MEDICAMENTO',
            related_id=str(medicamento.id),
            metadata={
                'medicamento_nome': medicamento.nome,
                'current_stock': current_stock,
                'min_stock': min_stock,
                'medicamento_id': medicamento.id
            }
        )
    
    def create_expiry_alert(self, medicamento, days_to_expiry):
        """Cria alerta de vencimento próximo"""
        priority = 'CRITICAL' if days_to_expiry <= 7 else 'HIGH' if days_to_expiry <= 30 else 'MEDIUM'
        
        return self.create(
            title="Medicamento Próximo ao Vencimento",
            message=f"O medicamento {medicamento.nome} vence em {days_to_expiry} dias",
            notification_type='EXPIRY_WARNING',
            priority=priority,
            target_role='GERENTE',
            related_entity='MEDICAMENTO',
            related_id=str(medicamento.id),
            metadata={
                'medicamento_nome': medicamento.nome,
                'days_to_expiry': days_to_expiry,
                'expiry_date': medicamento.data_vencimento.isoformat() if medicamento.data_vencimento else None,
                'medicamento_id': medicamento.id
            }
        )


class InternalNotification(models.Model):
    """
    Modelo para notificações internas do sistema
    """
    
    TYPE_CHOICES = [
        ('STOCK_LOW', 'Estoque Baixo'),
        ('EXPIRY_WARNING', 'Próximo ao Vencimento'),
        ('EXPIRED_ITEM', 'Item Vencido'),
        ('OUT_OF_STOCK', 'Sem Estoque'),
        ('SYSTEM_ALERT', 'Alerta do Sistema'),
        ('USER_ACTION', 'Ação do Usuário'),
        ('SECURITY_ALERT', 'Alerta de Segurança'),
    ]
    
    PRIORITY_CHOICES = [
        ('LOW', 'Baixa'),
        ('MEDIUM', 'Média'),
        ('HIGH', 'Alta'),
        ('CRITICAL', 'Crítica'),
    ]
    
    TARGET_ROLE_CHOICES = [
        ('GERENTE', 'Gerentes'),
        ('BALCONISTA', 'Balconistas'),
        ('ALL', 'Todos'),
    ]
    
    ENTITY_CHOICES = [
        ('MEDICAMENTO', 'Medicamento'),
        ('CLIENTE', 'Cliente'),
        ('PEDIDO', 'Pedido'),
        ('USUARIO', 'Usuário'),
        ('SISTEMA', 'Sistema'),
    ]
    
    # Identificação única
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Conteúdo da notificação
    title = models.CharField(
        max_length=255,
        verbose_name="Título",
        help_text="Título resumido da notificação"
    )
    
    message = models.TextField(
        verbose_name="Mensagem",
        help_text="Conteúdo detalhado da notificação"
    )
    
    notification_type = models.CharField(
        max_length=20,
        choices=TYPE_CHOICES,
        verbose_name="Tipo",
        help_text="Categoria da notificação"
    )
    
    priority = models.CharField(
        max_length=10,
        choices=PRIORITY_CHOICES,
        default='MEDIUM',
        verbose_name="Prioridade",
        help_text="Nível de prioridade da notificação"
    )
    
    # Destinatários
    target_user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        verbose_name="Usuário Específico",
        help_text="Usuário específico (se não for para todos de um perfil)",
        related_name="notifications_received"
    )
    
    target_role = models.CharField(
        max_length=15,
        choices=TARGET_ROLE_CHOICES,
        null=True,
        blank=True,
        verbose_name="Perfil Alvo",
        help_text="Perfil de usuários que devem receber (se não for específico)"
    )
    
    # Informações temporais
    created_at = models.DateTimeField(
        default=timezone.now,
        verbose_name="Criada em",
        help_text="Momento da criação da notificação"
    )
    
    expires_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="Expira em",
        help_text="Momento em que a notificação expira (opcional)"
    )
    
    # Status
    is_read = models.BooleanField(
        default=False,
        verbose_name="Lida",
        help_text="Se a notificação foi lida"
    )
    
    is_active = models.BooleanField(
        default=True,
        verbose_name="Ativa",
        help_text="Se a notificação está ativa"
    )
    
    read_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="Lida em",
        help_text="Momento em que foi marcada como lida"
    )
    
    read_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Lida por",
        help_text="Usuário que marcou como lida",
        related_name="notifications_read"
    )
    
    # Entidade relacionada (opcional)
    related_entity = models.CharField(
        max_length=20,
        choices=ENTITY_CHOICES,
        null=True,
        blank=True,
        verbose_name="Entidade Relacionada",
        help_text="Tipo de entidade relacionada à notificação"
    )
    
    related_id = models.CharField(
        max_length=50,
        null=True,
        blank=True,
        verbose_name="ID da Entidade",
        help_text="ID da entidade relacionada"
    )
    
    # Ação recomendada
    action_url = models.URLField(
        null=True,
        blank=True,
        verbose_name="URL de Ação",
        help_text="Link para ação relacionada à notificação"
    )
    
    action_label = models.CharField(
        max_length=100,
        null=True,
        blank=True,
        verbose_name="Rótulo da Ação",
        help_text="Texto do botão/link de ação"
    )
    
    # Metadados adicionais
    metadata = models.JSONField(
        default=dict,
        blank=True,
        verbose_name="Metadados",
        help_text="Dados adicionais em formato JSON"
    )
    
    # Manager customizado
    objects = NotificationManager()
    
    class Meta:
        verbose_name = "Notificação Interna"
        verbose_name_plural = "Notificações Internas"
        ordering = ['-created_at', '-priority']
        indexes = [
            models.Index(fields=['target_user', 'is_read', 'is_active']),
            models.Index(fields=['target_role', 'is_read', 'is_active']),
            models.Index(fields=['notification_type', 'priority']),
            models.Index(fields=['created_at']),
            models.Index(fields=['expires_at']),
        ]
    
    def __str__(self):
        return f"{self.title} - {self.get_priority_display()}"
    
    def mark_as_read(self, user=None):
        """Marca a notificação como lida"""
        self.is_read = True
        self.read_at = timezone.now()
        if user:
            self.read_by = user
        self.save(update_fields=['is_read', 'read_at', 'read_by'])
    
    def is_expired(self):
        """Verifica se a notificação está expirada"""
        return self.expires_at and timezone.now() > self.expires_at
    
    def get_priority_color(self):
        """Retorna cor para exibição baseada na prioridade"""
        colors = {
            'LOW': '#28a745',      # Verde
            'MEDIUM': '#ffc107',   # Amarelo
            'HIGH': '#fd7e14',     # Laranja
            'CRITICAL': '#dc3545', # Vermelho
        }
        return colors.get(self.priority, '#6c757d')
    
    def get_type_icon(self):
        """Retorna ícone FontAwesome baseado no tipo"""
        icons = {
            'STOCK_LOW': 'fas fa-exclamation-triangle',
            'EXPIRY_WARNING': 'fas fa-calendar-times',
            'EXPIRED_ITEM': 'fas fa-times-circle',
            'OUT_OF_STOCK': 'fas fa-ban',
            'SYSTEM_ALERT': 'fas fa-info-circle',
            'USER_ACTION': 'fas fa-user-cog',
            'SECURITY_ALERT': 'fas fa-shield-alt',
        }
        return icons.get(self.notification_type, 'fas fa-bell')
    
    def can_be_seen_by(self, user):
        """Verifica se um usuário pode ver esta notificação"""
        if not self.is_active or self.is_expired():
            return False
        
        # Notificação específica para o usuário
        if self.target_user == user:
            return True
        
        # Notificação para um perfil específico
        if self.target_role and self.target_role == user.perfil:
            return True
        
        # Notificação para todos
        if self.target_role == 'ALL':
            return True
        
        return False
    
    def get_time_ago(self):
        """Retorna tempo decorrido desde a criação"""
        from django.utils.timesince import timesince
        return timesince(self.created_at)
    
    @classmethod
    def cleanup_expired(cls):
        """Remove notificações expiradas"""
        now = timezone.now()
        return cls.objects.filter(
            expires_at__lt=now,
            is_active=True
        ).update(is_active=False)
    
    @classmethod
    def create_for_role(cls, title, message, notification_type, target_role, priority='MEDIUM', **kwargs):
        """Cria notificação para um perfil específico"""
        return cls.objects.create(
            title=title,
            message=message,
            notification_type=notification_type,
            target_role=target_role,
            priority=priority,
            **kwargs
        )
    
    @classmethod
    def create_for_user(cls, title, message, notification_type, target_user, priority='MEDIUM', **kwargs):
        """Cria notificação para um usuário específico"""
        return cls.objects.create(
            title=title,
            message=message,
            notification_type=notification_type,
            target_user=target_user,
            priority=priority,
            **kwargs
        )