from django.contrib import admin
from django.urls import path
from django.contrib.auth import views as auth_views
from django.shortcuts import render
from . import views # Importa as views do nosso app Farmacia
from .views import listPillsView
from .user_views import (
    UserManagementListView,
    UserManagementCreateView, 
    UserManagementUpdateView,
    UserManagementDeleteView,
    toggle_user_status,
    reset_user_password
)
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('', views.home, name='home'),
    path('admin/', admin.site.urls),
    path('login/', auth_views.LoginView.as_view(template_name='farmacia/login.html'), name='login'),
    path('logout/', views.custom_logout_view, name='logout'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('access-denied/', lambda request: render(request, 'farmacia/access_denied.html'), name='access_denied'),
    # path('pedidos/exportar_pdf/', views.exportar_pedidos_pdf, name='exportar_pedidos_pdf'),
    # path('pedidos/exportar_xlsx/', views.exportar_pedidos_xlsx, name='exportar_pedidos_xlsx'),

    #USER DATA
    path('recover/', views.recoverPwssd, name='recover'),
    path('registration/', views.createUser, name='registration'),

    #CLIENTES
    path('clientes/',views.ClienteListView.as_view(), name='listar_clientes'),
    path('clientes/cadastro/', views.ClienteCreateView.as_view(), name='create_cliente'),
    path('clientes/<int:pk>/editar', views.ClienteUpdateView.as_view(), name='editar_cliente'),
    path('clientes/<int:pk>/deletar/', views.ClienteDeleteView.as_view(), name='deletar_cliente'),

    #CRUD MEDICAMENTOS
    path('listar_medicamentos/', listPillsView.as_view(), name='listar_medicamentos'),
    path('listar_medicamentos/novo/', views.createPill, name='adicionar_medicamento'),
    path('listar_medicamentos/<int:pk>/editar/', views.updatePill, name='editar_medicamento'),
    path('listar_medicamentos/<int:pk>/deletar/', views.deletePill, name='deletar_medicamento'),
    path('medicamentos/filtros/', views.MedicamentoFiltroView.as_view(), name='filtros_medicamentos'),

    #PEDIDOS
    path('pedidos/',views.PedidoListView.as_view(), name='listar_pedidos'),
    path('pedidos/criar/', views.criar_pedido, name='criar_pedido'),
    path('pedidos/filtros/', views.PedidoFiltroView.as_view(), name='filtros_pedidos'),
    path('pedidos/<str:pk>/', views.PedidoDetailView.as_view(), name='detalhe_pedido'),

    #RELATÓRIOS
    # path('relatorios/cliente-medicamento/', views.RelatorioClienteMedicamentoView.as_view(), name='relatorio_cliente_medicamento'),
    path('relatorios/cliente-medicamento/', views.relatorio_cliente_medicamento, name='relatorio_cliente_medicamento'),
    
    #GERENCIAMENTO DE USUÁRIOS (apenas gerentes)
    path('usuarios/', UserManagementListView.as_view(), name='user_management_list'),
    path('usuarios/criar/', UserManagementCreateView.as_view(), name='user_management_create'),
    path('usuarios/<int:pk>/editar/', UserManagementUpdateView.as_view(), name='user_management_update'),
    path('usuarios/<int:pk>/deletar/', UserManagementDeleteView.as_view(), name='user_management_delete'),
    path('usuarios/<int:user_id>/toggle-status/', toggle_user_status, name='toggle_user_status'),
    path('usuarios/<int:user_id>/reset-password/', reset_user_password, name='reset_user_password'),
]

#Só terá efeito quando DEBUG=True em settings.py
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)