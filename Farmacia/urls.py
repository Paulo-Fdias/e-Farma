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

    #USER DATA
    path('recover/', views.recoverPwssd, name='recover'),
    path('registration/', views.createUser, name='registration'),

    #CRUD MEDICAMENTOS
    path('listar_medicamentos/', listPillsView.as_view(), name='listar_medicamentos'),
    path('listar_medicamentos/novo/', views.createPill, name='adicionar_medicamento'),
    path('listar_medicamentos/<int:pk>/editar/', views.updatePill, name='editar_medicamento'),
    path('listar_medicamentos/<int:pk>/deletar/', views.deletePill, name='deletar_medicamento'),
]

#Só terá efeito quando DEBUG=True em settings.py
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)