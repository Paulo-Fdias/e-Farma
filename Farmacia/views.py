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
from django.views.generic import ListView, CreateView, UpdateView, DeleteView, DetailView
#from pyexpat.errors import messages as pyMessages #old messages, use messages do proprio django
from django.contrib import messages
from .models import Medicamento, Cliente, ItemPedido, Pedido, Receita
from .forms import MedicamentoForm, ClienteForm, PedidoForm, ItemPedidoFormSet, ItemPedidoComReceitaForm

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

class PedidoDetailView(LoginRequiredMixin, DetailView):
    model = Pedido
    template_name = 'farmacia/detalhe_pedido.html'
    context_object_name = 'pedido'


class PedidoListView(LoginRequiredMixin, ListView):
    model = Pedido
    template_name = 'farmacia/listar_pedidos.html'
    context_object_name = 'pedidos'
    paginate_by = 20  # Mostra 20 pedidos por página
    ordering = ['-data_hora']  # Ordena pelos mais recentes

    def get_queryset(self):
        queryset = super().get_queryset().select_related('cliente', 'vendedor')

        # Pega as datas do formulário de filtro na URL
        data_inicio = self.request.GET.get('data_inicio')
        data_fim = self.request.GET.get('data_fim')

        if data_inicio:
            # __date__gte = "data maior ou igual a"
            queryset = queryset.filter(data_hora__date__gte=data_inicio)

        if data_fim:
            # __date__lte = "data menor ou igual a"
            queryset = queryset.filter(data_hora__date__lte=data_fim)

        return queryset

@login_required
def criar_pedido(request):
    # Instancia os formulários. Se a requisição for POST, preenche com os dados; se for GET, cria formulários vazios.
    pedido_form = PedidoForm(request.POST or None)
    item_pedido_formset = ItemPedidoFormSet(request.POST, request.FILES or None)

    if request.method == 'POST':
        # Verifica se o formulário principal e o conjunto de formulários de itens são válidos
        if pedido_form.is_valid() and item_pedido_formset.is_valid():

            # --- Bloco de Validação de Negócio (ANTES de tocar no banco de dados) ---
            estoque_suficiente = True
            itens_preenchidos = 0
            for form in item_pedido_formset:
                if form.cleaned_data and form.cleaned_data.get('medicamento'):
                    itens_preenchidos += 1
                    medicamento = form.cleaned_data.get('medicamento')
                    quantidade_pedida = form.cleaned_data.get('quantidade')

                    if quantidade_pedida <= 0:
                        form.add_error('quantidade', 'A quantidade deve ser maior que zero.')
                        estoque_suficiente = False  # Reutilizamos a flag para invalidar
                    elif medicamento.quantidade < quantidade_pedida:
                        form.add_error('quantidade', f"Estoque insuficiente. Disponível: {medicamento.quantidade}")
                        estoque_suficiente = False

            if itens_preenchidos == 0:
                item_pedido_formset.add_error(None, "É necessário adicionar pelo menos um medicamento ao pedido.")

            # Se alguma validação de negócio falhou, paramos e mostramos os erros
            if not estoque_suficiente or itens_preenchidos == 0:
                return render(request, 'farmacia/pedido_form.html', {
                    'pedido_form': pedido_form,
                    'item_pedido_formset': item_pedido_formset,
                    'titulo_pagina': 'Criar Novo Pedido'
                })

            # --- Bloco de Transação Atômica (garante a segurança da operação) ---
            try:
                with transaction.atomic():
                    # 1. Cria o objeto Pedido principal, mas não salva ainda
                    novo_pedido = pedido_form.save(commit=False)

                    # Gera um número único para o pedido
                    timestamp = timezone.now().strftime('%Y%m%d-%H%M%S')
                    aleatorio = random.randint(1000, 9999)
                    novo_pedido.numero = f'{timestamp}-{aleatorio}'

                    # Associa o usuário logado como o vendedor
                    novo_pedido.vendedor = request.user

                    # O valor será calculado depois, inicializamos com zero
                    novo_pedido.valor = 0

                    # Salva o Pedido principal para que ele tenha um ID
                    novo_pedido.save()

                    # 2. Itera sobre os itens para salvar, atualizar estoque e calcular valor
                    valor_total_calculado = 0
                    for form in item_pedido_formset:
                        # Processa apenas os formulários que foram preenchidos
                        if form.cleaned_data and form.cleaned_data.get('medicamento'):
                            medicamento = form.cleaned_data['medicamento']
                            quantidade = form.cleaned_data['quantidade']

                            # --- LÓGICA PARA A RECEITA OPCIONAL --- VERSÃO TEXTO
                            # receita_obj = None
                            # numero_receita = form.cleaned_data.get('numero_receita')
                            # # Se o usuário preencheu o número da receita para este item...
                            # if numero_receita:
                            #     receita_obj, created = ItemPedidoComReceitaForm.objects.get_or_create(
                            #         numero_receita=numero_receita,
                            #         defaults={
                            #             'nome_medico': form.cleaned_data.get('nome_medico', ''),
                            #             'crm': form.cleaned_data.get('crm', ''),
                            #             'data_emissao': form.cleaned_data.get('data_emissao')
                            #         }
                            #     )

                            # --- LÓGICA ATUALIZADA PARA O ARQUIVO --- versão arquivo
                            receita_obj = None
                            uploaded_file = form.cleaned_data.get('arquivo_receita')

                            # Se o usuário enviou um arquivo para este item...
                            if uploaded_file:
                                # Criamos um objeto Receita.
                                receita_obj = Receita.objects.create(
                                    # Geramos um número de receita único para referência
                                    numero_receita=f"PED-{novo_pedido.numero}-{form.cleaned_data.get('medicamento').id}",
                                    nome_medico="A ser preenchido",  # Placeholder
                                    crm="A ser preenchido",  # Placeholder
                                    data_emissao=timezone.now().date(),
                                    arquivo_receita=uploaded_file  # Atribuímos o arquivo
                                )

                            # ------------------------------------

                            # Cria o ItemPedido associado ao Pedido principal
                            ItemPedido.objects.create(
                                pedido=novo_pedido,
                                medicamento=medicamento,
                                quantidade=quantidade,
                                receita=receita_obj  # <-- Associa a receita ao item
                            )

                            # Adiciona o valor deste item ao valor total
                            valor_total_calculado += medicamento.preco * quantidade

                            # Atualiza o estoque do medicamento
                            medicamento.quantidade -= quantidade
                            medicamento.save()

                    # 3. Atualiza o Pedido principal com o valor total final e salva novamente
                    novo_pedido.valor = valor_total_calculado
                    novo_pedido.save()

                    messages.success(request, f"Pedido {novo_pedido.numero} criado com sucesso!")
                    # return redirect('dashboard')  # Redireciona para uma página de sucesso
                    return redirect('detalhe_pedido', pk=novo_pedido.pk)
            except Exception as e:
                # Captura qualquer erro inesperado durante a transação
                messages.error(request, f"Ocorreu um erro inesperado ao salvar o pedido: {e}")
    else:
        # Se for GET, instancia os formulários vazios
        pedido_form = PedidoForm()
        item_pedido_formset = ItemPedidoFormSet()
    # Contexto para a requisição GET (carregamento inicial da página)
    contexto = {
        'pedido_form': pedido_form,
        'item_pedido_formset': item_pedido_formset,
        'titulo_pagina': 'Criar Novo Pedido'
    }
    return render(request, 'farmacia/pedido_form.html', contexto)