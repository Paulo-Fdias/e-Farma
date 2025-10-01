from django import forms
from django.utils import timezone
from django.forms import inlineformset_factory
from .models import Medicamento, TipoVenda, Cliente, Pedido, ItemPedido

class SellTypeForm(forms.ModelForm):
    class Meta:
        model = TipoVenda
        fields = '__all__'

class MedicamentoForm(forms.ModelForm):
    class Meta:
        model = Medicamento
        fields = ['nome','dosagem', 'quantidade', 'preco', 'tipo_venda']

        # Opcional: Adicionar widgets para customizar o HTML
        widgets = {
            'nome': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nome do medicamento'}),
            'dosagem': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ex: 500mg'}),
            'quantidade': forms.NumberInput(attrs={'class': 'form-control'}),
            'preco': forms.NumberInput(attrs={'class': 'form-control'}),
            'tipo_venda': forms.Select(attrs={'class': 'form-select'}),
        }


class ClienteForm(forms.ModelForm):
    class Meta:
        model = Cliente
        fields = ['nome', 'cpf', 'telefone', 'email']  # Lista de campos do formulário

        widgets = {
            'nome': forms.TextInput(attrs={'placeholder': 'Nome completo do cliente'}),
            'cpf': forms.TextInput(attrs={'placeholder': '000.000.000-00'}),
            'telefone': forms.TextInput(attrs={'placeholder': '(00) 00000-0000'}),
            'email': forms.EmailInput(attrs={'placeholder': 'email@exemplo.com'}),
        }
#form pedido
class PedidoForm(forms.ModelForm):
    # # timestamp = timezone.now().strftime('%Y%m%d%H%M')
    # cliente = forms.ModelChoiceField(
    #     queryset=Cliente.objects.all(),
    #     label="Cliente",
    #     widget=forms.Select(attrs={'class': 'form-control'})
    # )

    # Adicionamos o campo 'numero' aqui, fora do Meta, para customizá-lo

    numero = forms.CharField(
        label="Número do Pedido",
        # O campo será desabilitado no HTML, impedindo a edição.
        widget=forms.TextInput(attrs={
            'placeholder': 'Será gerado automaticamente ao salvar',
            'disabled': True
        }),
        # required=False pois não esperamos que o usuário o envie.
        required=False
    )

    class Meta:
        model = Pedido
        # Apenas o campo 'cliente' será editável pelo usuário neste formulário.
        fields = ['cliente']
        widgets = {
            'cliente': forms.Select(attrs={'class': 'form-select'})
        }


# --- ALTERAÇÃO PARA VÁRIOS ITENS ---
ItemPedidoFormSet = inlineformset_factory(
    Pedido,
    ItemPedido,
    fields=('medicamento', 'quantidade'),
    # Agora exibimos 3 formulários de item em branco por padrão
    extra=1,
    can_delete=False,
    widgets={
        'medicamento': forms.Select(attrs={'class': 'form-select'}),
        'quantidade': forms.NumberInput(attrs={'class': 'form-control', 'value': 1}),
    }
)