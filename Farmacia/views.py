import time

# from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db import transaction
from usersApp.forms import CustomUserCreationForm
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse_lazy
from django.utils import timezone
import random
from django.contrib.auth.decorators import login_required
from django.views.generic import ListView, CreateView, UpdateView, DeleteView
#from pyexpat.errors import messages as pyMessages #old messages, use messages do proprio django
from django.contrib import messages
from .models import Medicamento, Cliente, ItemPedido
from .forms import MedicamentoForm, ClienteForm, PedidoForm, ItemPedidoFormSet

# View para a página inicial (após o logout)
def home(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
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

# OPERAÇÕES NOS CLIENTES


class ClienteListView(LoginRequiredMixin, ListView):
    model = Cliente
    template_name = 'farmacia/listar_clientes.html'  # Aponta para o nosso template
    context_object_name = 'clientes'  # Define o nome da lista no template
    paginate_by = 20  # Quantos clientes por página

    def get_queryset(self):
        queryset = super().get_queryset().order_by('nome') #Recupera a lista na forma original do BD e ordena por nome.
        termo_pesquisa = self.request.GET.get('q')
        campo_pesquisa = self.request.GET.get('search_field')

        if termo_pesquisa and campo_pesquisa:
            if campo_pesquisa == 'nome':
                queryset = queryset.filter(nome__icontains=termo_pesquisa)
            elif campo_pesquisa == 'cpf':
                queryset = queryset.filter(cpf__icontains=termo_pesquisa)
            elif campo_pesquisa == 'email':
                queryset = queryset.filter(email__icontains=termo_pesquisa)

        return queryset

class ClienteCreateView(LoginRequiredMixin, CreateView):
    model = Cliente
    form_class = ClienteForm
    template_name = 'farmacia/client_form.html'
    success_url = reverse_lazy('listar_clientes')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo_pagina'] = 'Cadastro de Clientes'
        return context

class ClienteUpdateView(LoginRequiredMixin, UpdateView):
    model = Cliente
    form_class = ClienteForm
    template_name = 'farmacia/client_form.html'
    success_url = reverse_lazy('listar_clientes')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo_pagina'] = 'Edição da ficha Cliente'
        return context

class ClienteDeleteView(LoginRequiredMixin, DeleteView):
    model = Cliente
    template_name = 'farmacia/cliente_confirm_delete.html'
    success_url = reverse_lazy('listar_clientes')
    context_object_name = 'cliente'

# PEDIDOS
@login_required
def criar_pedido(request):
    # Instancia os formulários. Se for POST, preenche com dados; se for GET, cria vazios.
    pedido_form = PedidoForm(request.POST or None)
    item_pedido_formset = ItemPedidoFormSet(request.POST or None)

    if request.method == 'POST':
        # Verifica se ambos, o formulário principal e o formset, são válidos
        if pedido_form.is_valid() and item_pedido_formset.is_valid():

            # --- VALIDAÇÃO DE ESTOQUE (Feita antes de tocar no banco de dados) ---
            estoque_suficiente = True
            itens_preenchidos = 0
            for form in item_pedido_formset:
                # 'cleaned_data' só existe se o formulário foi preenchido com algo
                if form.cleaned_data:
                    itens_preenchidos += 1
                    medicamento = form.cleaned_data.get('medicamento')
                    quantidade_pedida = form.cleaned_data.get('quantidade')

                    if medicamento and quantidade_pedida:
                        if medicamento.quantidade < quantidade_pedida:
                            form.add_error('quantidade',
                                           f"Estoque insuficiente para {medicamento.nome}. Disponível: {medicamento.quantidade}")
                            estoque_suficiente = False

            # Garante que pelo menos um item foi adicionado ao pedido
            if itens_preenchidos == 0:
                # Adiciona um erro geral ao formset se nenhum item foi preenchido
                item_pedido_formset.add_error(None, "É necessário adicionar pelo menos um item ao pedido.")

            # Se a validação de estoque falhou ou nenhum item foi adicionado, paramos aqui.
            if not estoque_suficiente or itens_preenchidos == 0:
                return render(request, 'farmacia/pedido_form.html', {
                    'pedido_form': pedido_form,
                    'item_pedido_formset': item_pedido_formset,
                    'titulo_pagina': 'Criar Novo Pedido'
                })

            # --- TRANSAÇÃO ATÔMICA (Garante a consistência do banco de dados) ---

            with transaction.atomic():
                # 1. Salva o Pedido principal
                novo_pedido = pedido_form.save(commit=False)
                timestamp = timezone.now().strftime('%Y%m%d-%H%M%S')
                aleatorio = random.randint(1000, 9999)
                novo_pedido.numero = f'PEDIDO-{timestamp}-{aleatorio}'
                novo_pedido.vendedor = request.user
                novo_pedido.valor_total_venda = 0  # Inicializa com zero
                novo_pedido.save()

                # 2. Salva os Itens do Pedido e atualiza o estoque (A CORREÇÃO PRINCIPAL ESTÁ AQUI)
                valor_total_calculado = 0
                for form in item_pedido_formset:
                    # Processa apenas os formulários que foram preenchidos
                    if form.cleaned_data:
                        medicamento = form.cleaned_data['medicamento']
                        quantidade = form.cleaned_data['quantidade']

                        # Cria o ItemPedido manualmente, associando ao Pedido principal
                        ItemPedido.objects.create(
                            pedido=novo_pedido,
                            medicamento=medicamento,
                            quantidade=quantidade
                        )

                        # Calcula o valor total
                        valor_total_calculado += medicamento.preco * quantidade

                        # Atualiza o estoque do medicamento
                        medicamento.quantidade -= quantidade
                        medicamento.save()

                # 3. Atualiza o Pedido principal com o valor total final
                novo_pedido.valor_total_venda = valor_total_calculado
                novo_pedido.save()

                # Se tudo deu certo, redireciona
                messages.success(request, f"Pedido {novo_pedido.numero} criado com sucesso!")
                return redirect('dashboard')

            # except Exception as e:
            #     print(f"ERRO NA TRANSAÇÃO: {e}")
            #     pedido_form.add_error(None,
            #                           "Ocorreu um erro inesperado ao salvar o pedido. Por favor, tente novamente.")

    # Contexto para a requisição GET (primeira vez que a página é carregada)
    contexto = {
        'pedido_form': pedido_form,
        'item_pedido_formset': item_pedido_formset,
        'titulo_pagina': 'Criar Novo Pedido'
    }
    return render(request, 'farmacia/pedido_form.html', contexto)