from django import forms
from .models import Medicamento, TipoVenda

class SellTypeForm(forms.ModelForm):
    class Meta:
        model = TipoVenda
        fields = '__all__'

class MedicamentoForm(forms.ModelForm):
    class Meta:
        model = Medicamento
        fields = ['nome', 'quantidade', 'preco', 'tipo_venda']

        # Opcional: Adicionar widgets para customizar o HTML
        widgets = {
            'nome': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nome do medicamento'}),
            'quantidade': forms.NumberInput(attrs={'class': 'form-control'}),
            'preco': forms.NumberInput(attrs={'class': 'form-control'}),
            'tipo_venda': forms.Select(attrs={'class': 'form-select'}),
        }