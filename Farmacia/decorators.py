from functools import wraps
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect, render
from django.contrib import messages
from django.http import HttpResponseForbidden


def gerente_required(view_func):
    """
    Decorator que permite acesso apenas para usuários com perfil de Gerente.
    """
    @wraps(view_func)
    @login_required
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_gerente():
            return render(request, 'farmacia/access_denied.html', status=403)
        return view_func(request, *args, **kwargs)
    return _wrapped_view


def balconista_or_gerente_required(view_func):
    """
    Decorator que permite acesso para usuários com perfil de Balconista ou Gerente.
    """
    @wraps(view_func)
    @login_required
    def _wrapped_view(request, *args, **kwargs):
        if not (request.user.is_balconista() or request.user.is_gerente()):
            return render(request, 'farmacia/access_denied.html', status=403)
        return view_func(request, *args, **kwargs)
    return _wrapped_view


def gerente_or_staff_required(view_func):
    """
    Decorator que permite acesso para usuários Gerente ou staff do Django.
    """
    @wraps(view_func)
    @login_required
    def _wrapped_view(request, *args, **kwargs):
        if not (request.user.is_gerente() or request.user.is_staff):
            return render(request, 'farmacia/access_denied.html', status=403)
        return view_func(request, *args, **kwargs)
    return _wrapped_view


# Mixins para Class-Based Views

class GerenteRequiredMixin(LoginRequiredMixin):
    """
    Mixin que permite acesso apenas para usuários com perfil de Gerente.
    """
    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        
        if not request.user.is_gerente():
            return render(request, 'farmacia/access_denied.html', status=403)
        
        return super().dispatch(request, *args, **kwargs)


class BalconistaOrGerenteRequiredMixin(LoginRequiredMixin):
    """
    Mixin que permite acesso para usuários com perfil de Balconista ou Gerente.
    """
    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        
        if not (request.user.is_balconista() or request.user.is_gerente()):
            return render(request, 'farmacia/access_denied.html', status=403)
        
        return super().dispatch(request, *args, **kwargs)


class GerenteOrStaffRequiredMixin(LoginRequiredMixin):
    """
    Mixin que permite acesso para usuários Gerente ou staff do Django.
    """
    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        
        if not (request.user.is_gerente() or request.user.is_staff):
            return render(request, 'farmacia/access_denied.html', status=403)
        
        return super().dispatch(request, *args, **kwargs)


# Mixins combinados com permissões específicas

class GerentePermissionMixin(GerenteRequiredMixin, PermissionRequiredMixin):
    """
    Mixin que combina verificação de perfil Gerente com permissões específicas.
    """
    pass


class StockManagementMixin(GerenteRequiredMixin):
    """
    Mixin específico para gerenciamento de estoque (apenas gerentes).
    """
    def dispatch(self, request, *args, **kwargs):
        response = super().dispatch(request, *args, **kwargs)
        # Aqui poderiam ser adicionadas verificações extras se necessário
        return response


class UserManagementMixin(GerenteRequiredMixin):
    """
    Mixin específico para gerenciamento de usuários (apenas gerentes).
    """
    def dispatch(self, request, *args, **kwargs):
        response = super().dispatch(request, *args, **kwargs)
        # Aqui poderiam ser adicionadas verificações extras se necessário
        return response


class ReportsViewMixin(GerenteRequiredMixin):
    """
    Mixin específico para visualização de relatórios (apenas gerentes).
    """
    def dispatch(self, request, *args, **kwargs):
        response = super().dispatch(request, *args, **kwargs)
        # Aqui poderiam ser adicionadas verificações extras se necessário
        return response


class DeliveryRegistrationMixin(BalconistaOrGerenteRequiredMixin):
    """
    Mixin específico para registro de entregas (balconistas e gerentes).
    """
    def dispatch(self, request, *args, **kwargs):
        response = super().dispatch(request, *args, **kwargs)
        # Aqui poderiam ser adicionadas verificações extras se necessário
        return response


class DataConsultationMixin(BalconistaOrGerenteRequiredMixin):
    """
    Mixin específico para consulta de dados (balconistas e gerentes).
    """
    def dispatch(self, request, *args, **kwargs):
        response = super().dispatch(request, *args, **kwargs)
        # Aqui poderiam ser adicionadas verificações extras se necessário
        return response