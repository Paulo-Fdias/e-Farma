import threading
from .audit_models import AuditLog

# Thread local storage para armazenar o usuário atual
_thread_local = threading.local()


class AuditMiddleware:
    """
    Middleware para capturar informações de auditoria automaticamente
    """
    
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        # Armazenar informações do request no thread local
        _thread_local.user = getattr(request, 'user', None)
        _thread_local.request = request
        
        response = self.get_response(request)
        
        # Limpar thread local após a requisição
        if hasattr(_thread_local, 'user'):
            del _thread_local.user
        if hasattr(_thread_local, 'request'):
            del _thread_local.request
        
        return response


def get_current_user():
    """
    Função helper para obter o usuário atual em qualquer lugar do código
    """
    return getattr(_thread_local, 'user', None)


def get_current_request():
    """
    Função helper para obter o request atual em qualquer lugar do código
    """
    return getattr(_thread_local, 'request', None)


def audit_signal_operation(sender, instance, action, **kwargs):
    """
    Função para ser usada em signals do Django para auditoria automática
    """
    user = get_current_user()
    request = get_current_request()
    
    if not user or not user.is_authenticated:
        return
    
    # Mapear modelo para entidade
    model_name = sender.__name__.upper()
    entity_mapping = {
        'MEDICAMENTO': 'MEDICAMENTO',
        'CLIENTE': 'CLIENTE',
        'PEDIDO': 'PEDIDO',
        'CUSTOMUSER': 'USUARIO',
        'ITEMPEDIDO': 'PEDIDO',
    }
    
    entity = entity_mapping.get(model_name, 'SISTEMA')
    
    # Determinar criticidade baseada no modelo
    criticality = 'MEDIUM'
    if model_name in ['MEDICAMENTO', 'CUSTOMUSER']:
        criticality = 'HIGH'
    elif action == 'DELETE':
        criticality = 'HIGH'
    
    # Gerar descrição
    description = f"Signal {action} para {model_name}: {str(instance)}"
    
    try:
        AuditLog.objects.create(
            user=user,
            action=action.upper(),
            entity=entity,
            entity_id=str(instance.pk) if hasattr(instance, 'pk') else None,
            entity_name=str(instance),
            description=description,
            criticality=criticality,
            ip_address=getattr(request, 'META', {}).get('REMOTE_ADDR') if request else None,
            user_agent=getattr(request, 'META', {}).get('HTTP_USER_AGENT') if request else None,
            session_key=getattr(request, 'session', {}).get('session_key') if request else None,
            success=True
        )
    except Exception as e:
        print(f"Erro na auditoria por signal: {e}")