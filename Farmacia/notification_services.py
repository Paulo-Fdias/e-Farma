from django.db.models import Q, Count
from django.utils import timezone
from datetime import timedelta, date
from .notification_models import InternalNotification
from .models import Medicamento, Pedido
from django.contrib.auth import get_user_model
import logging

User = get_user_model()
logger = logging.getLogger(__name__)


class NotificationService:
    """
    Serviço central para gerenciamento de notificações internas
    """
    
    # Configurações padrão
    DEFAULT_STOCK_THRESHOLD = 10
    EXPIRY_WARNING_DAYS = [7, 30, 60]  # Alertar com 7, 30 e 60 dias de antecedência
    
    @classmethod
    def check_stock_levels(cls, threshold=None):
        """
        Verifica medicamentos com estoque baixo e cria alertas
        """
        if threshold is None:
            threshold = cls.DEFAULT_STOCK_THRESHOLD
        
        alerts_created = 0
        low_stock_items = Medicamento.objects.filter(
            quantidade__lte=threshold,
            quantidade__gt=0  # Ainda tem estoque, mas baixo
        )
        
        for medicamento in low_stock_items:
            # Verifica se já existe um alerta ativo para este medicamento
            existing_alert = InternalNotification.objects.filter(
                notification_type='STOCK_LOW',
                related_entity='MEDICAMENTO',
                related_id=str(medicamento.id),
                is_active=True,
                is_read=False
            ).exists()
            
            if not existing_alert:
                InternalNotification.objects.create_stock_alert(
                    medicamento=medicamento,
                    current_stock=medicamento.quantidade,
                    min_stock=threshold
                )
                alerts_created += 1
                logger.info(f"Alerta de estoque baixo criado para {medicamento.nome}")
        
        return alerts_created
    
    @classmethod
    def check_out_of_stock(cls):
        """
        Verifica medicamentos sem estoque e cria alertas críticos
        """
        alerts_created = 0
        out_of_stock_items = Medicamento.objects.filter(quantidade=0)
        
        for medicamento in out_of_stock_items:
            # Verifica se já existe um alerta ativo
            existing_alert = InternalNotification.objects.filter(
                notification_type='OUT_OF_STOCK',
                related_entity='MEDICAMENTO',
                related_id=str(medicamento.id),
                is_active=True,
                is_read=False
            ).exists()
            
            if not existing_alert:
                InternalNotification.objects.create(
                    title="Medicamento Sem Estoque",
                    message=f"O medicamento {medicamento.nome} está completamente sem estoque",
                    notification_type='OUT_OF_STOCK',
                    priority='CRITICAL',
                    target_role='GERENTE',
                    related_entity='MEDICAMENTO',
                    related_id=str(medicamento.id),
                    metadata={
                        'medicamento_nome': medicamento.nome,
                        'medicamento_id': medicamento.id
                    }
                )
                alerts_created += 1
                logger.warning(f"Alerta de falta de estoque criado para {medicamento.nome}")
        
        return alerts_created
    
    @classmethod
    def check_expiry_dates(cls):
        """
        Verifica medicamentos próximos ao vencimento e cria alertas
        """
        alerts_created = 0
        today = date.today()
        
        for days in cls.EXPIRY_WARNING_DAYS:
            warning_date = today + timedelta(days=days)
            
            # Medicamentos que vencem em X dias
            expiring_items = Medicamento.objects.filter(
                data_vencimento__lte=warning_date,
                data_vencimento__gt=today,
                quantidade__gt=0  # Apenas se ainda há estoque
            )
            
            for medicamento in expiring_items:
                days_to_expiry = (medicamento.data_vencimento - today).days
                
                # Verifica se já existe alerta para este período
                existing_alert = InternalNotification.objects.filter(
                    notification_type='EXPIRY_WARNING',
                    related_entity='MEDICAMENTO',
                    related_id=str(medicamento.id),
                    is_active=True,
                    is_read=False
                ).exists()
                
                if not existing_alert:
                    InternalNotification.objects.create_expiry_alert(
                        medicamento=medicamento,
                        days_to_expiry=days_to_expiry
                    )
                    alerts_created += 1
                    logger.info(f"Alerta de vencimento criado para {medicamento.nome} ({days_to_expiry} dias)")
        
        return alerts_created
    
    @classmethod
    def check_expired_items(cls):
        """
        Verifica medicamentos já vencidos e cria alertas críticos
        """
        alerts_created = 0
        today = date.today()
        
        expired_items = Medicamento.objects.filter(
            data_vencimento__lt=today,
            quantidade__gt=0  # Ainda há estoque vencido
        )
        
        for medicamento in expired_items:
            # Verifica se já existe alerta ativo
            existing_alert = InternalNotification.objects.filter(
                notification_type='EXPIRED_ITEM',
                related_entity='MEDICAMENTO',
                related_id=str(medicamento.id),
                is_active=True,
                is_read=False
            ).exists()
            
            if not existing_alert:
                days_expired = (today - medicamento.data_vencimento).days
                InternalNotification.objects.create(
                    title="Medicamento Vencido",
                    message=f"O medicamento {medicamento.nome} está vencido há {days_expired} dias e ainda possui {medicamento.quantidade} unidades em estoque",
                    notification_type='EXPIRED_ITEM',
                    priority='CRITICAL',
                    target_role='GERENTE',
                    related_entity='MEDICAMENTO',
                    related_id=str(medicamento.id),
                    metadata={
                        'medicamento_nome': medicamento.nome,
                        'days_expired': days_expired,
                        'current_stock': medicamento.quantidade,
                        'expiry_date': medicamento.data_vencimento.isoformat(),
                        'medicamento_id': medicamento.id
                    }
                )
                alerts_created += 1
                logger.error(f"Alerta de medicamento vencido criado para {medicamento.nome}")
        
        return alerts_created
    
    @classmethod
    def validate_medication_delivery(cls, medicamento, quantidade_solicitada, user):
        """
        Valida se um medicamento pode ser entregue e cria alertas para balconistas se necessário
        """
        alerts = []
        today = date.today()
        
        # Verifica se o medicamento está vencido
        if medicamento.data_vencimento and medicamento.data_vencimento < today:
            days_expired = (today - medicamento.data_vencimento).days
            alert = InternalNotification.objects.create(
                title="Tentativa de Entrega de Medicamento Vencido",
                message=f"ATENÇÃO: Tentativa de entrega do medicamento {medicamento.nome} que está vencido há {days_expired} dias!",
                notification_type='EXPIRED_ITEM',
                priority='CRITICAL',
                target_user=user,
                related_entity='MEDICAMENTO',
                related_id=str(medicamento.id),
                metadata={
                    'medicamento_nome': medicamento.nome,
                    'days_expired': days_expired,
                    'user_id': user.id,
                    'quantidade_solicitada': quantidade_solicitada
                }
            )
            alerts.append(alert)
        
        # Verifica disponibilidade de estoque
        if medicamento.quantidade < quantidade_solicitada:
            alert = InternalNotification.objects.create(
                title="Estoque Insuficiente",
                message=f"Tentativa de entrega de {quantidade_solicitada} unidades do medicamento {medicamento.nome}, mas há apenas {medicamento.quantidade} em estoque",
                notification_type='OUT_OF_STOCK',
                priority='HIGH',
                target_user=user,
                related_entity='MEDICAMENTO',
                related_id=str(medicamento.id),
                metadata={
                    'medicamento_nome': medicamento.nome,
                    'quantidade_solicitada': quantidade_solicitada,
                    'quantidade_disponivel': medicamento.quantidade,
                    'user_id': user.id
                }
            )
            alerts.append(alert)
        
        # Verifica se está próximo ao vencimento (menos de 30 dias)
        elif medicamento.data_vencimento:
            days_to_expiry = (medicamento.data_vencimento - today).days
            if 0 < days_to_expiry <= 30:
                priority = 'HIGH' if days_to_expiry <= 7 else 'MEDIUM'
                alert = InternalNotification.objects.create(
                    title="Medicamento Próximo ao Vencimento",
                    message=f"O medicamento {medicamento.nome} que está sendo entregue vence em {days_to_expiry} dias",
                    notification_type='EXPIRY_WARNING',
                    priority=priority,
                    target_user=user,
                    related_entity='MEDICAMENTO',
                    related_id=str(medicamento.id),
                    metadata={
                        'medicamento_nome': medicamento.nome,
                        'days_to_expiry': days_to_expiry,
                        'user_id': user.id,
                        'quantidade_entregue': quantidade_solicitada
                    }
                )
                alerts.append(alert)
        
        return alerts
    
    @classmethod
    def run_daily_checks(cls):
        """
        Executa todas as verificações diárias de forma automática
        """
        results = {
            'stock_alerts': cls.check_stock_levels(),
            'out_of_stock_alerts': cls.check_out_of_stock(),
            'expiry_alerts': cls.check_expiry_dates(),
            'expired_alerts': cls.check_expired_items(),
            'cleanup_count': InternalNotification.cleanup_expired()
        }
        
        total_alerts = sum([v for k, v in results.items() if k != 'cleanup_count'])
        
        if total_alerts > 0:
            logger.info(f"Verificação diária concluída: {total_alerts} novos alertas criados")
        
        return results
    
    @classmethod
    def get_user_notifications(cls, user, unread_only=True):
        """
        Retorna notificações para um usuário específico
        """
        notifications = InternalNotification.objects.for_user(user).filter(is_active=True)
        
        if unread_only:
            notifications = notifications.filter(is_read=False)
        
        return notifications.order_by('-priority', '-created_at')
    
    @classmethod
    def get_notification_count(cls, user, unread_only=True):
        """
        Retorna o número de notificações para um usuário
        """
        return cls.get_user_notifications(user, unread_only).count()
    
    @classmethod
    def mark_all_as_read(cls, user):
        """
        Marca todas as notificações do usuário como lidas
        """
        notifications = cls.get_user_notifications(user, unread_only=True)
        count = notifications.count()
        
        notifications.update(
            is_read=True,
            read_at=timezone.now(),
            read_by=user
        )
        
        return count
    
    @classmethod
    def create_system_alert(cls, title, message, priority='MEDIUM', target_role='ALL', **kwargs):
        """
        Cria um alerta geral do sistema
        """
        return InternalNotification.objects.create(
            title=title,
            message=message,
            notification_type='SYSTEM_ALERT',
            priority=priority,
            target_role=target_role,
            related_entity='SISTEMA',
            **kwargs
        )
    
    @classmethod
    def create_user_action_alert(cls, title, message, target_user, priority='LOW', **kwargs):
        """
        Cria um alerta específico para ação do usuário
        """
        return InternalNotification.objects.create(
            title=title,
            message=message,
            notification_type='USER_ACTION',
            priority=priority,
            target_user=target_user,
            related_entity='USUARIO',
            related_id=str(target_user.id),
            **kwargs
        )


class NotificationContext:
    """
    Contexto de notificações para templates
    """
    
    @classmethod
    def get_context(cls, user):
        """
        Retorna contexto completo de notificações para um usuário
        """
        if not user or not user.is_authenticated:
            return {
                'notifications': [],
                'unread_count': 0,
                'critical_count': 0,
                'has_notifications': False
            }
        
        notifications = NotificationService.get_user_notifications(user, unread_only=True)
        critical_notifications = notifications.filter(priority='CRITICAL')
        
        return {
            'notifications': notifications[:10],  # Últimas 10
            'unread_count': notifications.count(),
            'critical_count': critical_notifications.count(),
            'has_notifications': notifications.exists(),
            'latest_notifications': notifications[:5]  # Para dropdown
        }