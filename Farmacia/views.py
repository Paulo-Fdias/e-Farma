import time

from django.contrib.auth.forms import UserCreationForm
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
#from pyexpat.errors import messages as pyMessages #old messages, use messages do proprio django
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
        form = UserCreationForm()
    return render(request, 'farmacia/CreateUserForm.html',{'form': form})
# View para o dashboard (requer login)
@login_required
def dashboard(request):
    return render(request, 'Farmacia/dashboard.html')


def listPills(request):
    contexto = {'medicamentos': Medicamento.objects.all()}
    return render(request, 'farmacia/listar_medicamentos.html', contexto)