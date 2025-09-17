from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .forms import CustomUserCreationForm, CustomUserChangeForm
from .models import CustomUser

class CustomUserAdmin(UserAdmin):
    add_form = CustomUserCreationForm
    form = CustomUserChangeForm
    model = CustomUser
    # Campos a serem exibidos na lista de usuários no admin
    list_display = ['username', 'email', 'first_name', 'last_name', 'cargo', 'is_staff']
    # Campos que aparecerão no formulário de edição do admin
    fieldsets = UserAdmin.fieldsets + (
        (None, {'fields': ('cargo', 'cpf')}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        (None, {'fields': ('cargo', 'cpf')}),
    )

admin.site.register(CustomUser, CustomUserAdmin)