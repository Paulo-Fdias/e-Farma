import time

from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.mixins import LoginRequiredMixin

from usersApp.forms import CustomUserCreationForm
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.views.generic import ListView
#from pyexpat.errors import messages as pyMessages #old messages, use messages do proprio django
from django.contrib import messages
from .models import Medicamento
from .forms import MedicamentoForm

# View para a página inicial (após o logout)
def home(request):
    return render(request, 'Farmacia/home.html')
def recoverPwssd(request):
    return render(request, template_name='farmacia/password_reset.html')
def createUser(request):
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            form.save()
            username = form.cleaned_data.get('username')
            # password = form.cleaned_data.get('password2') #A senha ta pura aqui. Apenas para uso de teste. RETIRAR QUANDO N NECESSARIO
            # message = messages.success(request, f'Usuário {username}, com senha {password} cadastrado com sucesso!   Redirecionando para pagina de login.\n{username}\n{password}')
            # print(message)
            message = {
                'message': True,
                'username': username,
                # 'password': password,
            }
            print(message)
            return render(request, 'Farmacia/CreateUserForm.html',{'message':message})
    else:
        form = CustomUserCreationForm()
    return render(request, 'farmacia/CreateUserForm.html',{'form': form})


# FBV.old
# def listPills(request):
#     contexto = {'medicamentos': Medicamento.objects.all()}
#     return contexto
# View para o dashboard (requer login)
@login_required
def dashboard(request):
    context = {
        'medicamentos': Medicamento.objects.order_by('-id')[:5],  # Passamos a lista para o template
        'total_medicamentos': Medicamento.objects.count(),
    }
    return render(request, 'Farmacia/dashboard.html', context)



# @login_required
class listPillsView(LoginRequiredMixin, ListView):
    model = Medicamento
    template_name = 'farmacia/listar_medicamentos.html'
    context_object_name = 'medicamentos'
    ordering = ['nome']

    def get_queryset(self):
        """
        Sobrescreve o método padrão para adicionar a lógica de filtro.
        """
        queryset = super().get_queryset()
        termo_pesquisa = self.request.GET.get('q', None)
        if termo_pesquisa:
            queryset = queryset.filter(nome__icontains=termo_pesquisa)
            # Filtra por nome, usando '__icontains' para uma busca "case-insensitive" (não diferencia maiúsculas/minúsculas)

        return queryset

#CUD

@login_required
def createPill(request):
    if request.method == 'POST':
        form = MedicamentoForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Medicamento cadastrado com sucesso.')
            return redirect('listar_medicamentos')  # precisa ter esse name na urls.py
    else:
        form = MedicamentoForm()
    return render(request, 'farmacia/medicamentos_form.html', {'form': form, 'acao': 'Cadastrar'})



@login_required
def updatePill(request, pk):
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

@login_required
def deletePill(request, pk):
    medicamento = get_object_or_404(Medicamento, pk=pk)
    if request.method == 'POST':
        medicamento.delete()
        messages.success(request, 'Medicamento excluído com sucesso.')
        return redirect('listar_medicamentos')
    return render(request, 'farmacia/medicamentos_confirm_delete.html', {'medicamento': medicamento})