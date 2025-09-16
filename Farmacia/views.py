import time

from django.contrib.auth.forms import UserCreationForm
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.views.generic import ListView
from django.contrib import messages
from .models import Medicamento
from .forms import MedicamentoForm


# View para a página inicial (após o logout)
def home(request):
    return render(request, 'Farmacia/home.html')


def recoverPwssd(request):
    return render(request, template_name='farmacia/password_reset')


def createUser(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            form.save()
            username = form.cleaned_data.get('username')
            message = {
                'message': True,
                'username': username,
            }
            print(message)
            return render(request, 'Farmacia/CreateUserForm.html', {'message': message})
    else:
        form = UserCreationForm()
    return render(request, 'farmacia/CreateUserForm.html', {'form': form})


# View para o dashboard (requer login)
@login_required
def dashboard(request):
    return render(request, 'Farmacia/dashboard.html')


# Listagem de medicamentos (CBV)
class listPillsView(ListView):
    model = Medicamento
    template_name = 'farmacia/listar_medicamentos.html'
    context_object_name = 'medicamentos'
    ordering = ['nome']


# ---------- CRUD de Medicamentos ----------

# Criar Medicamento
@login_required
def medicamento_create(request):
    if request.method == 'POST':
        form = MedicamentoForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Medicamento cadastrado com sucesso.')
            return redirect('listar_medicamentos')  # precisa ter esse name na urls.py
    else:
        form = MedicamentoForm()
    return render(request, 'farmacia/medicamentos_form.html', {'form': form, 'acao': 'Cadastrar'})


# Atualizar Medicamento
@login_required
def medicamento_update(request, pk):
    medicamento = get_object_or_404(Medicamento, pk=pk)
    if request.method == 'POST':
        form = MedicamentoForm(request.POST, instance=medicamento)
        if form.is_valid():
            form.save()
            messages.success(request, 'Medicamento atualizado com sucesso.')
            return redirect('listar_medicamentos')
    else:
        form = MedicamentoForm(instance=medicamento)
    return render(request, 'farmacia/medicamentos_form.html', {'form': form, 'acao': 'Alterar'})


# Excluir Medicamento
@login_required
def medicamento_delete(request, pk):
    medicamento = get_object_or_404(Medicamento, pk=pk)
    if request.method == 'POST':
        medicamento.delete()
        messages.success(request, 'Medicamento excluído com sucesso.')
        return redirect('listar_medicamentos')
    return render(request, 'farmacia/medicamentos_confirm_delete.html', {'medicamento': medicamento})

