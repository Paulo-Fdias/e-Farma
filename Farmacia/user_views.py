from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.views.generic import ListView, CreateView, UpdateView, DeleteView
from django.urls import reverse_lazy
from django.contrib.auth import get_user_model
from usersApp.forms import CustomUserCreationForm
from .decorators import UserManagementMixin, gerente_required
from .audit_decorators import AuditMixin
from django.contrib.auth.models import Group

User = get_user_model()


class UserManagementListView(AuditMixin, UserManagementMixin, ListView):
    """
    View para listar todos os usuários do sistema.
    Apenas gerentes têm acesso.
    """
    model = User
    template_name = 'farmacia/user_management/listar_usuarios.html'
    context_object_name = 'usuarios'
    paginate_by = 20
    audit_action = 'VIEW'
    audit_entity = 'USUARIO'
    audit_criticality = 'LOW'
    audit_action = 'VIEW'
    audit_entity = 'USUARIO'
    audit_criticality = 'LOW'
    ordering = ['username']

    def get_queryset(self):
        """Filtro opcional por perfil"""
        queryset = super().get_queryset()
        perfil_filtro = self.request.GET.get('perfil')
        
        if perfil_filtro and perfil_filtro in ['GERENTE', 'BALCONISTA']:
            queryset = queryset.filter(perfil=perfil_filtro)
        
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['perfil_filtro'] = self.request.GET.get('perfil', '')
        return context


class UserManagementCreateView(AuditMixin, UserManagementMixin, CreateView):
    """
    View para criar novos usuários do sistema.
    Apenas gerentes têm acesso.
    """
    model = User
    form_class = CustomUserCreationForm
    template_name = 'farmacia/user_management/criar_usuario.html'
    success_url = reverse_lazy('user_management_list')
    audit_criticality = 'CRITICAL'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo_pagina'] = 'Criar Novo Usuário'
        context['acao'] = 'Criar'
        return context

    def form_valid(self, form):
        """Atribui o usuário ao grupo correto baseado no perfil"""
        response = super().form_valid(form)
        
        # Atribuir ao grupo correto
        if self.object.perfil == 'GERENTE':
            grupo = Group.objects.get(name='Gerentes')
        else:
            grupo = Group.objects.get(name='Balconistas')
        
        self.object.groups.clear()
        self.object.groups.add(grupo)
        
        messages.success(self.request, f'Usuário {self.object.username} criado com sucesso!')
        return response


class UserManagementUpdateView(AuditMixin, UserManagementMixin, UpdateView):
    """
    View para editar usuários existentes.
    Apenas gerentes têm acesso.
    """
    model = User
    fields = ['username', 'first_name', 'last_name', 'email', 'perfil', 'is_active']
    template_name = 'farmacia/user_management/editar_usuario.html'
    success_url = reverse_lazy('user_management_list')
    audit_criticality = 'CRITICAL'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo_pagina'] = 'Editar Usuário'
        context['acao'] = 'Editar'
        return context

    def form_valid(self, form):
        """Atualiza o grupo do usuário se o perfil mudou"""
        old_perfil = User.objects.get(pk=self.object.pk).perfil
        response = super().form_valid(form)
        
        # Se o perfil mudou, atualizar o grupo
        if old_perfil != self.object.perfil:
            if self.object.perfil == 'GERENTE':
                grupo = Group.objects.get(name='Gerentes')
            else:
                grupo = Group.objects.get(name='Balconistas')
            
            self.object.groups.clear()
            self.object.groups.add(grupo)
        
        messages.success(self.request, f'Usuário {self.object.username} atualizado com sucesso!')
        return response


class UserManagementDeleteView(UserManagementMixin, DeleteView):
    """
    View para desativar usuários.
    Apenas gerentes têm acesso.
    Não permite que gerentes se deletem.
    """
    model = User
    template_name = 'farmacia/user_management/usuario_confirm_delete.html'
    success_url = reverse_lazy('user_management_list')
    context_object_name = 'usuario'

    def dispatch(self, request, *args, **kwargs):
        """Impede que o gerente delete a si mesmo"""
        user_to_delete = self.get_object()
        
        if user_to_delete == request.user:
            messages.error(request, 'Você não pode deletar sua própria conta!')
            return redirect('user_management_list')
        
        return super().dispatch(request, *args, **kwargs)

    def delete(self, request, *args, **kwargs):
        """Em vez de deletar, desativa o usuário"""
        self.object = self.get_object()
        self.object.is_active = False
        self.object.save()
        
        messages.success(request, f'Usuário {self.object.username} foi desativado com sucesso!')
        return redirect(self.success_url)


@gerente_required  
def toggle_user_status(request, user_id):
    """
    View para ativar/desativar usuários rapidamente.
    """
    user = get_object_or_404(User, id=user_id)
    
    if user == request.user:
        messages.error(request, 'Você não pode desativar sua própria conta!')
        return redirect('user_management_list')
    
    # Alterna o status
    user.is_active = not user.is_active
    user.save()
    
    status_msg = 'ativado' if user.is_active else 'desativado'
    messages.success(request, f'Usuário {user.username} foi {status_msg} com sucesso!')
    
    return redirect('user_management_list')


@gerente_required
def reset_user_password(request, user_id):
    """
    View para resetar senha de usuário.
    """
    user = get_object_or_404(User, id=user_id)
    
    if request.method == 'POST':
        new_password = request.POST.get('new_password')
        confirm_password = request.POST.get('confirm_password')
        
        if new_password and new_password == confirm_password:
            user.set_password(new_password)
            user.save()
            messages.success(request, f'Senha do usuário {user.username} foi alterada com sucesso!')
            return redirect('user_management_list')
        else:
            messages.error(request, 'Senhas não conferem!')
    
    return render(request, 'farmacia/user_management/reset_password.html', {
        'usuario': user
    })