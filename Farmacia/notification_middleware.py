from django.utils.deprecation import MiddlewareMixin
from django.contrib.auth import get_user_model
from .notification_services import NotificationService
import logging

User = get_user_model()
logger = logging.getLogger(__name__)


class NotificationMiddleware(MiddlewareMixin):
    """
    Middleware para interceptar operações e gerar notificações automáticas
    """
    
    def process_request(self, request):
        """
        Processa a requisição para adicionar contexto de notificações
        """
        # Adiciona o contexto de notificações na request para uso em views
        if hasattr(request, 'user') and request.user.is_authenticated:
            try:
                request.notification_context = {
                    'unread_count': NotificationService.get_notification_count(request.user, unread_only=True),
                    'service': NotificationService
                }
            except Exception:
                # Em caso de erro, define valores padrão
                request.notification_context = {
                    'unread_count': 0,
                    'service': NotificationService
                }
        return None
    
    def process_response(self, request, response):
        """
        Processa a resposta para verificar se alguma ação crítica foi executada
        """
        # Verifica se é uma operação de entrega/venda que precisa de validação
        if (hasattr(request, 'user') and 
            request.user.is_authenticated and 
            request.method == 'POST' and
            '/pedido' in request.path):
            
            # Aqui seria o lugar para interceptar operações de pedidos
            # e verificar medicamentos sendo entregues
            pass
        
        return response


class AutoNotificationMiddleware(MiddlewareMixin):
    """
    Middleware para verificações automáticas periódicas de notificações
    """
    
    # Configurações de frequência
    CHECK_FREQUENCY_MINUTES = 60  # Verificar a cada 60 minutos
    
    def __init__(self, get_response):
        self.get_response = get_response
        self.last_check = None
        super().__init__(get_response)
    
    def __call__(self, request):
        # Verifica se é hora de executar verificações automáticas
        if self._should_run_checks():
            try:
                self._run_background_checks()
            except Exception as e:
                logger.error(f"Erro nas verificações automáticas de notificações: {e}")
        
        response = self.get_response(request)
        return response
    
    def _should_run_checks(self):
        """
        Determina se é hora de executar as verificações automáticas
        """
        from django.utils import timezone
        from datetime import timedelta
        
        if self.last_check is None:
            return True
        
        time_since_last_check = timezone.now() - self.last_check
        return time_since_last_check >= timedelta(minutes=self.CHECK_FREQUENCY_MINUTES)
    
    def _run_background_checks(self):
        """
        Executa verificações automáticas em background
        """
        from django.utils import timezone
        
        try:
            # Executa as verificações
            results = NotificationService.run_daily_checks()
            
            # Atualiza timestamp da última verificação
            self.last_check = timezone.now()
            
            # Log dos resultados
            total_alerts = sum([v for k, v in results.items() if k != 'cleanup_count'])
            if total_alerts > 0:
                logger.info(f"Verificação automática: {total_alerts} novos alertas criados")
            
        except Exception as e:
            logger.error(f"Erro na verificação automática de notificações: {e}")
            raise