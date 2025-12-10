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
from .audit_views import (
    AuditLogListView,
    AuditLogDetailView,
    audit_dashboard,
    audit_export_csv,
    audit_stats_api,
    audit_user_activity
)
from .notification_views import (
    notification_center,
    mark_notification_read,
    mark_all_notifications_read,
    get_notification_count,
    notification_dropdown,
    notification_management,
    run_manual_checks,
    create_system_notification,
    notification_detail,
    dismiss_notification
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
    
    #AUDITORIA E LOGS (apenas gerentes)
    path('auditoria/', audit_dashboard, name='audit_dashboard'),
    path('auditoria/logs/', AuditLogListView.as_view(), name='audit_logs'),
    path('auditoria/logs/<int:pk>/', AuditLogDetailView.as_view(), name='audit_log_detail'),
    path('auditoria/export/', audit_export_csv, name='audit_export_csv'),
    path('auditoria/api/stats/', audit_stats_api, name='audit_stats_api'),
    path('auditoria/usuario/<int:user_id>/', audit_user_activity, name='audit_user_activity'),
    
    #NOTIFICAÇÕES INTERNAS
    path('notifications/', notification_center, name='notification_center'),
    path('notifications/mark-read/<uuid:notification_id>/', mark_notification_read, name='mark_notification_read'),
    path('notifications/mark-all-read/', mark_all_notifications_read, name='mark_all_notifications_read'),
    path('notifications/count/', get_notification_count, name='get_notification_count'),
    path('notifications/dropdown/', notification_dropdown, name='notification_dropdown'),
    path('notifications/<uuid:notification_id>/', notification_detail, name='notification_detail'),
    path('notifications/dismiss/<uuid:notification_id>/', dismiss_notification, name='dismiss_notification'),
    
    #GERENCIAMENTO DE NOTIFICAÇÕES (apenas gerentes)
    path('notifications/management/', notification_management, name='notification_management'),
    path('notifications/run-checks/', run_manual_checks, name='run_manual_checks'),
    path('notifications/create-system/', create_system_notification, name='create_system_notification'),
]

#Só terá efeito quando DEBUG=True em settings.py
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)