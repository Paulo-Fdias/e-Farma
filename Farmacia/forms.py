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
        fields = ['nome', 'cpf', 'telefone', 'email', 'dtNascimento']  # Lista de campos do formulário

        widgets = {
            'nome': forms.TextInput(attrs={'placeholder': 'Nome completo do cliente'}),
            'cpf': forms.TextInput(attrs={'placeholder': '000.000.000-00'}),
            'telefone': forms.TextInput(attrs={'placeholder': '(00) 00000-0000'}),
            'email': forms.EmailInput(attrs={'placeholder': 'email@exemplo.com'}),
            'dtNascimento': forms.DateInput(
                format='%Y-%m-%d', # Formato que o HTML <input type="date"> espera
                attrs={'type': 'date'}
            ),
        }
#form pedido


class PedidoForm(forms.ModelForm):
    numero = forms.CharField(
        label="Número do Pedido",
        widget=forms.TextInput(attrs={
            'placeholder': 'Será gerado automaticamente ao salvar',
            'disabled': True
        }),
        required=False
    )

    class Meta:
        # A LINHA ESSENCIAL QUE PROVAVELMENTE ESTÁ FALTANDO É ESTA:
        model = Pedido

        # Os campos que o usuário irá preencher
        fields = ['cliente', 'endereco', 'receita']

        # Widgets para estilização (opcional, mas bom ter)
        widgets = {
            'cliente': forms.Select(attrs={'class': 'form-select'}),
            'endereco': forms.TextInput(
                attrs={'class': 'form-control', 'placeholder': 'Opcional: Digite o endereço para entrega'}),
            'receita': forms.Select(attrs={'class': 'form-select'}),
        }

# --- ALTERAÇÃO PARA VÁRIOS ITENS ---
ItemPedidoFormSet = inlineformset_factory(
    Pedido,
    ItemPedido,
    fields=('medicamento', 'quantidade'),
    extra=1, # Começamos com 1 e adicionamos mais com JavaScript
    can_delete=False,
    widgets={
        'medicamento': forms.Select(attrs={'class': 'form-select'}),
        'quantidade': forms.NumberInput(attrs={'class': 'form-control', 'value': 1}),
    }
)