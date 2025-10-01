from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .forms import CustomUserCreationForm, CustomUserChangeForm
from .models import CustomUser
from Farmacia.models import TipoVenda, Medicamento, Cliente, Pedido, ItemPedido, Receita, Vendedor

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
# Registrando os modelos para que apareçam na área administrativa
admin.site.register(TipoVenda)
admin.site.register(Medicamento)
admin.site.register(Cliente)
admin.site.register(Pedido)
admin.site.register(ItemPedido)
admin.site.register(Receita)
admin.site.register(Vendedor)