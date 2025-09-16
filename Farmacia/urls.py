from django.contrib import admin
from django.urls import path
from django.contrib.auth import views as auth_views
from . import views
from .views import listPillsView

urlpatterns = [
    path('', views.home, name='home'),
    path('admin/', admin.site.urls),

    # Autenticação
    path('login/', auth_views.LoginView.as_view(template_name='farmacia/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(template_name='farmacia/login.html'), name='logout'),

    # Usuário
    path('dashboard/', views.dashboard, name='dashboard'),
    path('recover/', views.recoverPwssd, name='recover'),
    path('registration/', views.createUser, name='registration'),

    # Medicamentos
    path('listar_medicamentos/', listPillsView.as_view(), name='listar_medicamentos'),
    path('listar_medicamentos/novo/', views.medicamento_create, name='adicionar_medicamento'),
    path('listar_medicamentos/<int:pk>/editar/', views.medicamento_update, name='editar_medicamento'),
    path('listar_medicamentos/<int:pk>/deletar/', views.medicamento_delete, name='deletar_medicamento'),
]
