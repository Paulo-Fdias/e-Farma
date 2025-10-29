from django.contrib import admin
from django.urls import path
from django.contrib.auth import views as auth_views
from . import views # Importa as views do nosso app Farmacia
from .views import listPillsView
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('', views.home, name='home'),
    path('admin/', admin.site.urls),
    path('login/', auth_views.LoginView.as_view(template_name='farmacia/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('dashboard/', views.dashboard, name='dashboard'),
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
]

#Só terá efeito quando DEBUG=True em settings.py
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)