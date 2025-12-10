from functools import wraps
from django.utils import timezone
from .audit_models import AuditLog
import json


def get_client_ip(request):
    """Extrai o IP do cliente da requisição"""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip


class AuditMixin:
    """
    Mixin para auditar automaticamente operações em class-based views
    """
    audit_action = None
    audit_entity = None
    audit_criticality = 'MEDIUM'
    
    def dispatch(self, request, *args, **kwargs):
        response = super().dispatch(request, *args, **kwargs)
        
        # Determinar ação baseada no método HTTP
        if not self.audit_action:
            if hasattr(self, 'get_object') and request.method == 'GET':
                action = 'VIEW'
            elif request.method == 'POST':
                if hasattr(self, 'object') and self.object and hasattr(self.object, 'pk') and self.object.pk:
                    action = 'UPDATE'
                else:
                    action = 'CREATE'
            elif request.method == 'DELETE':
                action = 'DELETE'
            else:
                action = 'VIEW'
        else:
            action = self.audit_action
        
        # Determinar entidade baseada no modelo
        if not self.audit_entity:
            model_name = self.model.__name__.upper()
            entity_mapping = {
                'MEDICAMENTO': 'MEDICAMENTO',
                'CLIENTE': 'CLIENTE', 
                'PEDIDO': 'PEDIDO',
                'CUSTOMUSER': 'USUARIO',
            }
            entity = entity_mapping.get(model_name, 'SISTEMA')
        else:
            entity = self.audit_entity
        
        # Obter informações do objeto
        obj = None
        if hasattr(self, 'object') and self.object:
            obj = self.object
        elif hasattr(self, 'get_object'):
            try:
                obj = self.get_object()
            except:
                obj = None
        
        # Criar log de auditoria
        try:
            description = f"{action.title()} de {entity.lower()}"
            if obj:
                description += f": {str(obj)}"
            
            AuditLog.objects.create(
                user=request.user if request.user.is_authenticated else None,
                action=action,
                entity=entity,
                entity_id=str(obj.pk) if obj and hasattr(obj, 'pk') else None,
                entity_name=str(obj) if obj else None,
                description=description,
                criticality=self.audit_criticality,
                ip_address=get_client_ip(request),
                user_agent=request.META.get('HTTP_USER_AGENT', ''),
                success=True,
                session_key=request.session.session_key
            )
        except Exception as e:
            print(f"Erro na auditoria: {e}")
        
        return response


def audit_operation(action, entity, criticality='MEDIUM', description_template=None):
    """
    Decorator para auditar operações automaticamente
    
    Args:
        action: Tipo da ação (CREATE, UPDATE, DELETE, VIEW)
        entity: Entidade afetada (MEDICAMENTO, CLIENTE, PEDIDO, etc.)
        criticality: Nível de criticidade (LOW, MEDIUM, HIGH, CRITICAL)
        description_template: Template da descrição (pode usar {user}, {entity}, etc.)
    """
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            # Executar a função original
            try:
                response = view_func(request, *args, **kwargs)
                success = True
                error_msg = None
            except Exception as e:
                success = False
                error_msg = str(e)
                response = None
            
            # Preparar dados para auditoria
            user = request.user if request.user.is_authenticated else None
            
            # Extrair ID da entidade se estiver nos kwargs
            entity_id = kwargs.get('pk') or kwargs.get('id') or kwargs.get(f'{entity.lower()}_id')
            
            # Gerar descrição automática se não fornecida
            if description_template:
                description = description_template.format(
                    user=user.username if user else 'Anônimo',
                    entity=entity.lower(),
                    action=action.lower(),
                    entity_id=entity_id or 'N/A'
                )
            else:
                description = f"Operação {action.lower()} na entidade {entity.lower()}"
                if entity_id:
                    description += f" (ID: {entity_id})"
            
            # Criar log de auditoria
            try:
                AuditLog.objects.create(
                    user=user,
                    action=action,
                    entity=entity,
                    entity_id=str(entity_id) if entity_id else None,
                    description=description,
                    criticality=criticality,
                    ip_address=get_client_ip(request),
                    user_agent=request.META.get('HTTP_USER_AGENT', ''),
                    success=success,
                    error_message=error_msg,
                    session_key=request.session.session_key
                )
            except Exception as audit_error:
                # Se a auditoria falhar, logar o erro mas não interromper o fluxo
                print(f"Erro na auditoria: {audit_error}")
            
            # Re-lançar exceção se houve erro na função original
            if not success:
                raise Exception(error_msg)
            
            return response
        return wrapper
    return decorator


def audit_model_change(action, entity, obj=None, previous_values=None, new_values=None):
    """
    Função helper para auditar mudanças em modelos
    Pode ser chamada diretamente nos signals do Django
    
    Args:
        action: CREATE, UPDATE, DELETE
        entity: Tipo da entidade
        obj: Instância do objeto
        previous_values: Valores antes da alteração (dict)
        new_values: Valores após a alteração (dict)
    """
    def _model_to_dict(instance, exclude_fields=None):
        """Converte modelo para dicionário para auditoria"""
        if not instance:
            return None
            
        exclude_fields = exclude_fields or ['password', 'last_login', 'date_joined']
        data = {}
        
        for field in instance._meta.fields:
            if field.name not in exclude_fields:
                value = getattr(instance, field.name)
                # Converter valores para tipos serializáveis
                if hasattr(value, 'isoformat'):  # datetime objects
                    value = value.isoformat()
                elif hasattr(value, 'pk'):  # Foreign key objects
                    value = str(value)
                data[field.name] = value
        return data
    
    try:
        # Determinar criticidade baseada na entidade e ação
        criticality = 'MEDIUM'
        if action == 'DELETE':
            criticality = 'HIGH'
        elif entity in ['USUARIO', 'MEDICAMENTO'] and action == 'UPDATE':
            criticality = 'HIGH'
        elif entity == 'PEDIDO':
            criticality = 'MEDIUM'
        
        # Preparar valores para auditoria
        if obj and not new_values:
            new_values = _model_to_dict(obj)
        
        # Gerar descrição
        if obj:
            entity_name = str(obj)
            entity_id = str(obj.pk)
        else:
            entity_name = None
            entity_id = None
        
        description = f"{action.title()} de {entity.lower()}"
        if entity_name:
            description += f": {entity_name}"
        
        # Criar log sem request (para uso em signals)
        AuditLog.objects.create(
            user=None,  # Será preenchido via middleware se necessário
            action=action,
            entity=entity,
            entity_id=entity_id,
            entity_name=entity_name,
            description=description,
            criticality=criticality,
            previous_values=previous_values,
            new_values=new_values,
            success=True
        )
    except Exception as e:
        print(f"Erro na auditoria do modelo: {e}")


# Decorators específicos para cada tipo de operação

def audit_create(entity, criticality='MEDIUM'):
    """Decorator para auditar criações"""
    return audit_operation(
        'CREATE', 
        entity, 
        criticality, 
        f"Usuário {{user}} criou {entity.lower()} (ID: {{entity_id}})"
    )


def audit_update(entity, criticality='MEDIUM'):
    """Decorator para auditar atualizações"""
    return audit_operation(
        'UPDATE', 
        entity, 
        criticality, 
        f"Usuário {{user}} atualizou {entity.lower()} (ID: {{entity_id}})"
    )


def audit_delete(entity, criticality='HIGH'):
    """Decorator para auditar exclusões"""
    return audit_operation(
        'DELETE', 
        entity, 
        criticality, 
        f"Usuário {{user}} excluiu {entity.lower()} (ID: {{entity_id}})"
    )


def audit_view(entity, criticality='LOW'):
    """Decorator para auditar visualizações (relatórios, dados sensíveis)"""
    return audit_operation(
        'VIEW', 
        entity, 
        criticality, 
        f"Usuário {{user}} visualizou {entity.lower()}"
    )


def audit_login(view_func):
    """Decorator específico para auditar logins"""
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        response = view_func(request, *args, **kwargs)
        
        # Verificar se o login foi bem-sucedido
        if request.user.is_authenticated:
            AuditLog.objects.create(
                user=request.user,
                action='LOGIN',
                entity='SISTEMA',
                description=f"Login realizado pelo usuário {request.user.username}",
                criticality='LOW',
                ip_address=get_client_ip(request),
                user_agent=request.META.get('HTTP_USER_AGENT', ''),
                session_key=request.session.session_key,
                success=True
            )
        
        return response
    return wrapper


def audit_access_denied(view_func):
    """Decorator para auditar tentativas de acesso negado"""
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        # Registrar tentativa de acesso negado
        user = request.user if request.user.is_authenticated else None
        
        AuditLog.objects.create(
            user=user,
            action='ACCESS_DENIED',
            entity='SISTEMA',
            description=f"Acesso negado para usuário {user.username if user else 'anônimo'}",
            criticality='MEDIUM',
            ip_address=get_client_ip(request),
            user_agent=request.META.get('HTTP_USER_AGENT', ''),
            session_key=request.session.session_key if hasattr(request, 'session') else None,
            success=False
        )
        
        return view_func(request, *args, **kwargs)
    return wrapper


class AuditMixin:
    """
    Mixin para adicionar funcionalidade de auditoria automaticamente 
    às Class-Based Views do Django
    """
    audit_action = None  # CREATE, UPDATE, DELETE, VIEW
    audit_entity = None  # MEDICAMENTO, CLIENTE, etc.
    audit_criticality = 'MEDIUM'  # LOW, MEDIUM, HIGH, CRITICAL
    
    def get_audit_action(self):
        """Determina a ação baseada na view"""
        if self.audit_action:
            return self.audit_action
        
        if hasattr(self, 'model'):
            if 'Create' in self.__class__.__name__:
                return 'CREATE'
            elif 'Update' in self.__class__.__name__:
                return 'UPDATE'
            elif 'Delete' in self.__class__.__name__:
                return 'DELETE'
            elif 'List' in self.__class__.__name__ or 'Detail' in self.__class__.__name__:
                return 'VIEW'
        
        return 'VIEW'
    
    def get_audit_entity(self):
        """Determina a entidade baseada no modelo"""
        if self.audit_entity:
            return self.audit_entity
        
        if hasattr(self, 'model'):
            model_name = self.model.__name__.upper()
            mapping = {
                'MEDICAMENTO': 'MEDICAMENTO',
                'CLIENTE': 'CLIENTE',
                'PEDIDO': 'PEDIDO',
                'CUSTOMUSER': 'USUARIO',
                'USER': 'USUARIO',
            }
            return mapping.get(model_name, 'SISTEMA')
        
        return 'SISTEMA'
    
    def get_audit_description(self, obj=None):
        """Gera descrição da operação"""
        action = self.get_audit_action()
        entity = self.get_audit_entity()
        user = self.request.user if hasattr(self, 'request') else None
        
        if obj:
            return f"Usuário {user.username if user else 'sistema'} {action.lower()}u {entity.lower()}: {str(obj)}"
        else:
            return f"Usuário {user.username if user else 'sistema'} {action.lower()}u {entity.lower()}"
    
    def create_audit_log(self, obj=None, success=True, error_msg=None):
        """Cria o log de auditoria"""
        try:
            user = self.request.user if hasattr(self, 'request') and self.request.user.is_authenticated else None
            
            AuditLog.objects.create(
                user=user,
                action=self.get_audit_action(),
                entity=self.get_audit_entity(),
                entity_id=str(obj.pk) if obj and hasattr(obj, 'pk') else None,
                entity_name=str(obj) if obj else None,
                description=self.get_audit_description(obj),
                criticality=self.audit_criticality,
                ip_address=get_client_ip(self.request) if hasattr(self, 'request') else None,
                user_agent=self.request.META.get('HTTP_USER_AGENT', '') if hasattr(self, 'request') else '',
                session_key=self.request.session.session_key if hasattr(self, 'request') and hasattr(self.request, 'session') else None,
                success=success,
                error_message=error_msg
            )
        except Exception as e:
            print(f"Erro ao criar log de auditoria: {e}")
    
    def form_valid(self, form):
        """Override para auditar operações de CREATE/UPDATE com sucesso"""
        try:
            response = super().form_valid(form)
            self.create_audit_log(obj=self.object, success=True)
            return response
        except Exception as e:
            self.create_audit_log(obj=None, success=False, error_msg=str(e))
            raise
    
    def delete(self, request, *args, **kwargs):
        """Override para auditar operações de DELETE"""
        obj = self.get_object()
        try:
            response = super().delete(request, *args, **kwargs)
            self.create_audit_log(obj=obj, success=True)
            return response
        except Exception as e:
            self.create_audit_log(obj=obj, success=False, error_msg=str(e))
            raise
    
    def get(self, request, *args, **kwargs):
        """Override para auditar visualizações (se necessário)"""
        response = super().get(request, *args, **kwargs)
        
        # Só audita visualizações se for configurado explicitamente
        if self.audit_action == 'VIEW' or 'Detail' in self.__class__.__name__:
            obj = self.get_object() if hasattr(self, 'get_object') else None
            self.create_audit_log(obj=obj, success=True)
        
        return response