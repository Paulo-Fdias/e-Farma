import time

import openpyxl
from openpyxl.styles import Font
# from django.contrib.auth.forms import UserCreationForm
from django.http import HttpResponse
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth import logout
from django.db import transaction
from usersApp.forms import CustomUserCreationForm
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse_lazy
from django.utils import timezone
import random
from django.contrib.auth.decorators import login_required
from django.views.generic import ListView, CreateView, UpdateView, DeleteView, DetailView, TemplateView
#from pyexpat.errors import messages as pyMessages #old messages, use messages do proprio django
from django.contrib import messages
from .models import Medicamento, Cliente, ItemPedido, Pedido, Receita, TipoVenda
from .forms import MedicamentoForm, ClienteForm, PedidoForm, ItemPedidoFormSet
from django.db.models import Q, Sum, Count, Avg
from decimal import Decimal
from django.contrib.auth import get_user_model
from .utils import render_to_pdf
from .decorators import (
    gerente_required, 
    balconista_or_gerente_required,
    GerenteRequiredMixin,
    BalconistaOrGerenteRequiredMixin,
    StockManagementMixin,
    UserManagementMixin,
    ReportsViewMixin,
    DeliveryRegistrationMixin,
    DataConsultationMixin
)
from .audit_decorators import (
    audit_create,
    audit_update, 
    audit_delete,
    audit_view,
    audit_login,
    AuditMixin
)

User = get_user_model()


# View para a página inicial (após o logout)
def home(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    return render(request, 'farmacia/home.html')


def custom_logout_view(request):
    """View personalizada de logout"""
    logout(request)
    return redirect('home')


def recoverPwssd(request):
    return render(request, template_name='farmacia/password_reset.html')


def createUser(request):
    # Permitir acesso para usuários não logados (registro público) ou para gerentes
    if request.user.is_authenticated and not request.user.is_gerente():
        return render(request, 'farmacia/access_denied.html', status=403)
    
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
            return render(request, 'Farmacia/CreateUserForm.html', {'message': message})
    else:
        form = CustomUserCreationForm()
    return render(request, 'farmacia/CreateUserForm.html', {'form': form})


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
class listPillsView(DataConsultationMixin, ListView):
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


# CUD

@gerente_required
@audit_create('MEDICAMENTO', 'HIGH')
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


@gerente_required
@audit_update('MEDICAMENTO', 'HIGH')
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


@gerente_required
@audit_delete('MEDICAMENTO', 'CRITICAL')
def deletePill(request, pk):
    medicamento = get_object_or_404(Medicamento, pk=pk)
    if request.method == 'POST':
        medicamento.delete()
        messages.success(request, 'Medicamento excluído com sucesso.')
        return redirect('listar_medicamentos')
    return render(request, 'farmacia/medicamentos_confirm_delete.html', {'medicamento': medicamento})


# OPERAÇÕES NOS CLIENTES


class ClienteListView(DataConsultationMixin, ListView):
    model = Cliente
    template_name = 'farmacia/listar_clientes.html'  # Aponta para o nosso template
    context_object_name = 'clientes'  # Define o nome da lista no template
    paginate_by = 20  # Quantos clientes por página

    def get_queryset(self):
        queryset = super().get_queryset().order_by(
            'nome')  # Recupera a lista na forma original do BD e ordena por nome.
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


class ClienteCreateView(AuditMixin, GerenteRequiredMixin, CreateView):
    model = Cliente
    form_class = ClienteForm
    template_name = 'farmacia/client_form.html'
    success_url = reverse_lazy('listar_clientes')
    audit_criticality = 'MEDIUM'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo_pagina'] = 'Cadastro de Clientes'
        return context


class ClienteUpdateView(AuditMixin, GerenteRequiredMixin, UpdateView):
    model = Cliente
    form_class = ClienteForm
    template_name = 'farmacia/client_form.html'
    success_url = reverse_lazy('listar_clientes')
    audit_criticality = 'HIGH'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo_pagina'] = 'Edição da ficha Cliente'
        return context


class ClienteDeleteView(AuditMixin, GerenteRequiredMixin, DeleteView):
    model = Cliente
    template_name = 'farmacia/cliente_confirm_delete.html'
    success_url = reverse_lazy('listar_clientes')
    context_object_name = 'cliente'
    audit_action = 'DELETE'
    audit_criticality = 'HIGH'


# PEDIDOS

class PedidoDetailView(DataConsultationMixin, DetailView):
    model = Pedido
    template_name = 'farmacia/detalhe_pedido.html'
    context_object_name = 'pedido'


class PedidoListView(DataConsultationMixin, ListView):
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


@balconista_or_gerente_required
@audit_create('PEDIDO', 'MEDIUM')
def criar_pedido(request):
    # Instancia os formulários. Se a requisição for POST, preenche com os dados; se for GET, cria formulários vazios.
    # pedido_form = PedidoForm(request.POST or None)
    # item_pedido_formset = ItemPedidoFormSet(request.POST, request.FILES )

    if request.method == 'POST':
        pedido_form = PedidoForm(request.POST)
        # IMPORTANTE: Passar request.FILES para o formset
        item_pedido_formset = ItemPedidoFormSet(request.POST, request.FILES)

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
                    timestamp = timezone.now().strftime('%Y%m%d-%H%M')
                    aleatorio = random.randint(0000, 9999)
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
                                #Criamos aqui um objeto para o cliente, com o intuito de utilizar os dados
                                cliente_obj = pedido_form.cleaned_data['cliente']

                                #Agora é possivel definirmos uma variavel com o caminho dinamicamente ao cliente logado e nºpedido
                                # novo_caminho = f"{cliente_obj.cpf}/{novo_pedido.numero}/{uploaded_file.name}"
                                # #Aqui atualizamo o uplaoded_file com o caminho customizado gerado
                                uploaded_file.name = f"{form.cleaned_data.get('medicamento').id}"
                                # Criamos um objeto Receita.
                                receita_obj = Receita.objects.create(
                                    # Geramos um número de receita único para referência
                                    numero_receita=f"{novo_pedido.numero}",
                                    # numero_receita=f"{novo_pedido.numero}",
                                    # medicamento=form.cleaned_data.get('medicamento').id,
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
                print(f"TIPO DO ERRO: {type(e)}")
                print(f"MENSAGEM DO ERRO: {e}")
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


# FILTROS AVANÇADOS DE MEDICAMENTOS

class MedicamentoFiltroView(StockManagementMixin, ListView):
    """
    View para filtros avançados de medicamentos.
    Permite filtrar por nome, dosagem, quantidade, preço, tipo de venda e data.
    """
    model = Medicamento
    template_name = 'farmacia/filtros_medicamentos.html'
    context_object_name = 'medicamentos'
    paginate_by = 20

    def get_queryset(self):
        """
        Aplica filtros baseados nos parâmetros da URL.
        """
        queryset = Medicamento.objects.select_related('tipo_venda').order_by('nome')

        # Filtro por nome
        nome = self.request.GET.get('nome', '').strip()
        if nome:
            queryset = queryset.filter(nome__icontains=nome)

        # Filtro por dosagem
        dosagem = self.request.GET.get('dosagem', '').strip()
        if dosagem:
            queryset = queryset.filter(dosagem__icontains=dosagem)

        # Filtro por quantidade mínima
        quantidade_min = self.request.GET.get('quantidade_min', '').strip()
        if quantidade_min:
            try:
                quantidade_min = int(quantidade_min)
                queryset = queryset.filter(quantidade__gte=quantidade_min)
            except ValueError:
                pass

        # Filtro por quantidade máxima
        quantidade_max = self.request.GET.get('quantidade_max', '').strip()
        if quantidade_max:
            try:
                quantidade_max = int(quantidade_max)
                queryset = queryset.filter(quantidade__lte=quantidade_max)
            except ValueError:
                pass

        # Filtro por preço mínimo
        preco_min = self.request.GET.get('preco_min', '').strip()
        if preco_min:
            try:
                preco_min = Decimal(preco_min)
                queryset = queryset.filter(preco__gte=preco_min)
            except (ValueError, TypeError):
                pass

        # Filtro por preço máximo
        preco_max = self.request.GET.get('preco_max', '').strip()
        if preco_max:
            try:
                preco_max = Decimal(preco_max)
                queryset = queryset.filter(preco__lte=preco_max)
            except (ValueError, TypeError):
                pass

        # Filtro por tipo de venda
        tipo_venda_id = self.request.GET.get('tipo_venda', '').strip()
        if tipo_venda_id:
            try:
                tipo_venda_id = int(tipo_venda_id)
                queryset = queryset.filter(tipo_venda_id=tipo_venda_id)
            except ValueError:
                pass

        # Filtro por estoque baixo (quantidade igual a zero ou abaixo de um limite)
        estoque_baixo = self.request.GET.get('estoque_baixo')
        if estoque_baixo == 'sim':
            limite_estoque = self.request.GET.get('limite_estoque', '5').strip()
            try:
                limite_estoque = int(limite_estoque)
                queryset = queryset.filter(quantidade__lte=limite_estoque)
            except ValueError:
                queryset = queryset.filter(quantidade__lte=5)

        # Filtro por ordenação
        ordenacao = self.request.GET.get('ordenacao', 'nome')
        if ordenacao == 'nome':
            queryset = queryset.order_by('nome')
        elif ordenacao == 'preco_asc':
            queryset = queryset.order_by('preco')
        elif ordenacao == 'preco_desc':
            queryset = queryset.order_by('-preco')
        elif ordenacao == 'quantidade_asc':
            queryset = queryset.order_by('quantidade')
        elif ordenacao == 'quantidade_desc':
            queryset = queryset.order_by('-quantidade')

        return queryset

    def get_context_data(self, **kwargs):
        """
        Adiciona dados extras ao contexto para o template.
        """
        context = super().get_context_data(**kwargs)

        # Lista de tipos de venda para o select
        context['tipos_venda'] = TipoVenda.objects.all().order_by('descricao')

        # Preserva os valores dos filtros no formulário
        context['filtros'] = {
            'nome': self.request.GET.get('nome', ''),
            'dosagem': self.request.GET.get('dosagem', ''),
            'quantidade_min': self.request.GET.get('quantidade_min', ''),
            'quantidade_max': self.request.GET.get('quantidade_max', ''),
            'preco_min': self.request.GET.get('preco_min', ''),
            'preco_max': self.request.GET.get('preco_max', ''),
            'tipo_venda': self.request.GET.get('tipo_venda', ''),
            'estoque_baixo': self.request.GET.get('estoque_baixo', ''),
            'limite_estoque': self.request.GET.get('limite_estoque', '5'),
            'ordenacao': self.request.GET.get('ordenacao', 'nome'),
        }

        # Estatísticas dos resultados
        if self.object_list:
            context['total_medicamentos'] = self.object_list.count()
            context['valor_total_estoque'] = sum(
                med.preco * med.quantidade for med in self.object_list
            )
            context['quantidade_total_estoque'] = sum(
                med.quantidade for med in self.object_list
            )
        else:
            context['total_medicamentos'] = 0
            context['valor_total_estoque'] = 0
            context['quantidade_total_estoque'] = 0

        return context


# FILTROS AVANÇADOS DE PEDIDOS
##TEMOS 2???????


class PedidoFiltroView(DataConsultationMixin, ListView):
    """
    View para filtros avançados de pedidos.
    Permite filtrar por medicamento, data, cliente, vendedor, valor, etc.
    """
    model = Pedido
    template_name = 'farmacia/filtros_pedidos.html'
    context_object_name = 'pedidos'
    paginate_by = 20

    def get_queryset(self):
        """
        Aplica filtros baseados nos parâmetros da URL.
        """
        queryset = Pedido.objects.select_related('cliente', 'vendedor', ).prefetch_related(
            'itempedido_set__medicamento').order_by('-data_hora')

        # Filtro por número do pedido
        numero = self.request.GET.get('numero', '').strip()
        if numero:
            queryset = queryset.filter(numero__icontains=numero)

        # Filtro por cliente
        cliente_nome = self.request.GET.get('cliente_nome', '').strip()
        if cliente_nome:
            queryset = queryset.filter(cliente__nome__icontains=cliente_nome)

        # Filtro por CPF do cliente
        cliente_cpf = self.request.GET.get('cliente_cpf', '').strip()
        if cliente_cpf:
            queryset = queryset.filter(cliente__cpf__icontains=cliente_cpf)

        # Filtro por vendedor
        vendedor_id = self.request.GET.get('vendedor', '').strip()
        if vendedor_id:
            try:
                vendedor_id = int(vendedor_id)
                queryset = queryset.filter(vendedor_id=vendedor_id)
            except ValueError:
                pass

        # Filtro por medicamento
        medicamento_nome = self.request.GET.get('medicamento_nome', '').strip()
        if medicamento_nome:
            queryset = queryset.filter(itempedido_set__medicamento__nome__icontains=medicamento_nome).distinct()

        # Filtro por medicamento específico (ID)
        medicamento_id = self.request.GET.get('medicamento_id', '').strip()
        if medicamento_id:
            try:
                medicamento_id = int(medicamento_id)
                queryset = queryset.filter(itempedido_set__medicamento_id=medicamento_id).distinct()
            except ValueError:
                pass

        # Filtro por data de início
        data_inicio = self.request.GET.get('data_inicio', '').strip()
        if data_inicio:
            queryset = queryset.filter(data_hora__date__gte=data_inicio)

        # Filtro por data de fim
        data_fim = self.request.GET.get('data_fim', '').strip()
        if data_fim:
            queryset = queryset.filter(data_hora__date__lte=data_fim)

        # Filtro por valor mínimo
        valor_min = self.request.GET.get('valor_min', '').strip()
        if valor_min:
            try:
                valor_min = Decimal(valor_min)
                queryset = queryset.filter(valor__gte=valor_min)
            except (ValueError, TypeError):
                pass

        # Filtro por valor máximo
        valor_max = self.request.GET.get('valor_max', '').strip()
        if valor_max:
            try:
                valor_max = Decimal(valor_max)
                queryset = queryset.filter(valor__lte=valor_max)
            except (ValueError, TypeError):
                pass

        # Filtro por pedidos com receita
        tem_receita = self.request.GET.get('tem_receita')
        if tem_receita == 'sim':
            queryset = queryset.filter(receita__isnull=False)
        elif tem_receita == 'nao':
            queryset = queryset.filter(receita__isnull=True)

        # Filtro por endereço de entrega
        endereco = self.request.GET.get('endereco', '').strip()
        if endereco:
            queryset = queryset.filter(endereco__icontains=endereco)

        # Filtro por período do dia
        periodo_dia = self.request.GET.get('periodo_dia')
        if periodo_dia == 'manha':
            queryset = queryset.filter(data_hora__time__range=('06:00', '11:59'))
        elif periodo_dia == 'tarde':
            queryset = queryset.filter(data_hora__time__range=('12:00', '17:59'))
        elif periodo_dia == 'noite':
            queryset = queryset.filter(data_hora__time__range=('18:00', '23:59'))
        elif periodo_dia == 'madrugada':
            queryset = queryset.filter(
                Q(data_hora__time__range=('00:00', '05:59')) |
                Q(data_hora__time__range=('00:00', '05:59'))
            )

        # Filtro por ordenação
        ordenacao = self.request.GET.get('ordenacao', '-data_hora')
        if ordenacao == 'data_asc':
            queryset = queryset.order_by('data_hora')
        elif ordenacao == 'data_desc':
            queryset = queryset.order_by('-data_hora')
        elif ordenacao == 'valor_asc':
            queryset = queryset.order_by('valor')
        elif ordenacao == 'valor_desc':
            queryset = queryset.order_by('-valor')
        elif ordenacao == 'cliente':
            queryset = queryset.order_by('cliente__nome')
        elif ordenacao == 'vendedor':
            queryset = queryset.order_by('vendedor__username')

        return queryset

    def get_context_data(self, **kwargs):
        """
        Adiciona dados extras ao contexto para o template.
        """
        context = super().get_context_data(**kwargs)

        # Lista de vendedores para o select
        context['vendedores'] = User.objects.filter(is_active=True).order_by('username')

        # Lista de medicamentos para o select
        context['medicamentos'] = Medicamento.objects.all().order_by('nome')

        # Preserva os valores dos filtros no formulário
        context['filtros'] = {
            'numero': self.request.GET.get('numero', ''),
            'cliente_nome': self.request.GET.get('cliente_nome', ''),
            'cliente_cpf': self.request.GET.get('cliente_cpf', ''),
            'vendedor': self.request.GET.get('vendedor', ''),
            'medicamento_nome': self.request.GET.get('medicamento_nome', ''),
            'medicamento_id': self.request.GET.get('medicamento_id', ''),
            'data_inicio': self.request.GET.get('data_inicio', ''),
            'data_fim': self.request.GET.get('data_fim', ''),
            'valor_min': self.request.GET.get('valor_min', ''),
            'valor_max': self.request.GET.get('valor_max', ''),
            'tem_receita': self.request.GET.get('tem_receita', ''),
            'endereco': self.request.GET.get('endereco', ''),
            'periodo_dia': self.request.GET.get('periodo_dia', ''),
            'ordenacao': self.request.GET.get('ordenacao', '-data_hora'),
        }

        # Estatísticas dos resultados
        if self.object_list:
            queryset_stats = self.get_queryset()
            context['total_pedidos'] = queryset_stats.count()
            context['valor_total_pedidos'] = queryset_stats.aggregate(
                total=Sum('valor')
            )['total'] or 0
            context['valor_medio_pedidos'] = queryset_stats.aggregate(
                media=Avg('valor')
            )['media'] or 0
            context['total_itens_vendidos'] = queryset_stats.aggregate(
                total_itens=Sum('itempedido__quantidade')
            )['total_itens'] or 0
        else:
            context['total_pedidos'] = 0
            context['valor_total_pedidos'] = 0
            context['valor_medio_pedidos'] = 0
            context['total_itens_vendidos'] = 0

        return context

# VIEW CENTRAL PARA RELATORIO E EXPORTAR DADOS
from .services import RelatorioServiceFactory, criar_filtros_pela_requisicao
from .utils import render_relatorio_html, render_relatorio_pdf, render_relatorio_xlsx

@gerente_required
@audit_view('RELATORIO', 'MEDIUM')
def relatorio_cliente_medicamento(request):
    """
    View única que busca os dados do relatório e decide o formato de saída
    (HTML, PDF, ou XLSX) baseado no parâmetro GET 'format'.
    """
    #SERVIÇO DO RELATORIO
    # 1. LÓGICA DE DADOS (Executada uma única vez)
    try:
        # Busca os filtros da URL
        filtros = criar_filtros_pela_requisicao(request.GET)

        # Chama o serviço para buscar os dados
        servico = RelatorioServiceFactory.criar_servico_cliente_medicamento()
        itens_relatorio = servico.gerar_relatorio_cliente_medicamento(filtros)
        resumo = servico.obter_resumo_relatorio(itens_relatorio)

    except Exception as e:
        messages.error(request, f"Erro ao gerar dados do relatório: {e}")
        return redirect('dashboard')  # Volta para o dashboard em caso de erro
    ##

    # resgata o formato solicitado pela pagina que chamou a FVIEW
    output_format = request.GET.get('format', 'html')  # O padrão é 'html'

    if output_format == 'pdf':
        return render_relatorio_pdf(request, itens_relatorio, resumo, filtros)

    elif output_format == 'xlsx':
        return render_relatorio_xlsx(request, itens_relatorio, resumo, filtros)

    else:  # 'html'
        return render_relatorio_html(request, itens_relatorio, resumo, filtros)


####################################################################
####################################################################
####################################################################
####################################################################



## as views abaixo foram movidas para o utils para organizar melhor o codigo. Mantenha-as comentada. É teste pode dar ERRO
# RELATÓRIO CLIENTE-MEDICAMENTO
# from .services import RelatorioServiceFactory, criar_filtros_pela_requisicao
# # #
# class RelatorioClienteMedicamentoView(LoginRequiredMixin, TemplateView):
#     """
#     View para exibir relatório de clientes e medicamentos.
#     Implementação seguindo principios SOLID - usa serviço dedicado para lógica de negócio.
#     """
#     template_name = 'farmacia/relatorio_cliente_medicamento.html'
#
#     def get_context_data(self, **kwargs):
#         """Monta contexto com dados do relatório e filtros"""
#         from .services import RelatorioServiceFactory, FiltroRelatorio
#
#         context = super().get_context_data(**kwargs)
#
#         # Criar filtros a partir dos parâmetros da URL
#         filtros = criar_filtros_pela_requisicao(self.request.GET)
#
#         # Usar o serviço para gerar o relatório
#         servico_relatorio = RelatorioServiceFactory.criar_servico_cliente_medicamento()
#         itens_relatorio = servico_relatorio.gerar_relatorio_cliente_medicamento(filtros)
#         resumo = servico_relatorio.obter_resumo_relatorio(itens_relatorio)
#
#         # Adicionar dados ao contexto
#         context.update({
#             'itens_relatorio': itens_relatorio,
#             'resumo': resumo,
#             'filtros': self._criar_contexto_filtros(filtros),
#             'clientes': Cliente.objects.all().order_by('nome'),
#             'medicamentos': Medicamento.objects.all().order_by('nome'),
#             'vendedores': User.objects.filter(is_active=True).order_by('username'),
#         })
#
#         return context
#
#     # MOVIDO #
#     # def _criar_filtros_da_requisicao(self):
#     #     """Cria objeto FiltroRelatorio a partir dos parâmetros GET"""
#     #     from .services import FiltroRelatorio
#     #
#     #     # Obter parâmetros da URL
#     #     data_inicio = self.request.GET.get('data_inicio')
#     #     data_fim = self.request.GET.get('data_fim')
#     #     cliente_id = self.request.GET.get('cliente_id')
#     #     medicamento_id = self.request.GET.get('medicamento_id')
#     #     vendedor_id = self.request.GET.get('vendedor_id')
#     #     valor_minimo = self.request.GET.get('valor_minimo')
#     #     valor_maximo = self.request.GET.get('valor_maximo')
#     #
#     #     # Converter e validar dados
#     #     print("Chegou aqui antes de chamar o serviço de filtro")
#     #     filtros = FiltroRelatorio()
#     #
#     #     if data_inicio:
#     #         try:
#     #             from datetime import datetime
#     #             filtros.data_inicio = datetime.strptime(data_inicio, '%Y-%m-%d').date()
#     #         except ValueError:
#     #             pass
#     #
#     #     if data_fim:
#     #         try:
#     #             from datetime import datetime
#     #             filtros.data_fim = datetime.strptime(data_fim, '%Y-%m-%d').date()
#     #         except ValueError:
#     #             pass
#     #
#     #     if cliente_id:
#     #         try:
#     #             filtros.cliente_id = int(cliente_id)
#     #         except ValueError:
#     #             pass
#     #
#     #     if medicamento_id:
#     #         try:
#     #             filtros.medicamento_id = int(medicamento_id)
#     #         except ValueError:
#     #             pass
#     #
#     #     if vendedor_id:
#     #         try:
#     #             filtros.vendedor_id = int(vendedor_id)
#     #         except ValueError:
#     #             pass
#     #
#     #     if valor_minimo:
#     #         try:
#     #             filtros.valor_minimo = float(valor_minimo)
#     #         except ValueError:
#     #             pass
#     #
#     #     if valor_maximo:
#     #         try:
#     #             filtros.valor_maximo = float(valor_maximo)
#     #         except ValueError:
#     #             pass
#     #
#     #     return filtros
#     # #
#     def _criar_contexto_filtros(self, filtros):
#         """Cria dicionário com valores dos filtros para o template"""
#         from .services import FiltroRelatorio
#
#         return {
#             'data_inicio': filtros.data_inicio.strftime('%Y-%m-%d') if filtros.data_inicio else '',
#             'data_fim': filtros.data_fim.strftime('%Y-%m-%d') if filtros.data_fim else '',
#             'cliente_id': str(filtros.cliente_id) if filtros.cliente_id else '',
#             'medicamento_id': str(filtros.medicamento_id) if filtros.medicamento_id else '',
#             'vendedor_id': str(filtros.vendedor_id) if filtros.vendedor_id else '',
#             'valor_minimo': str(filtros.valor_minimo) if filtros.valor_minimo else '',
#             'valor_maximo': str(filtros.valor_maximo) if filtros.valor_maximo else '',
#         }
#
# #Utilitários
# def exportar_pedidos_pdf(request):
#     """
#     Gera um PDF da lista de pedidos usando xhtml2pdf,
#     aplicando os mesmos filtros da ListView.
#     """
#     # 1. Reutiliza a lógica de filtragem da PedidoListView
#     list_view = PedidoListView()
#     list_view.request = request
#     queryset = list_view.get_queryset()
#
#     # 2. Prepara o contexto para o template do PDF
#     context = {
#         'pedidos': queryset,
#         'filtros': request.GET.dict(),
#         'data_exportacao': timezone.now()
#     }
#
#     # 3. Gera o PDF usando a nova função auxiliar
#     pdf_bytes = render_to_pdf('farmacia/pedido_pdf_template.html', context)
#
#     # 4. Verifica se o PDF foi gerado com sucesso
#     if pdf_bytes is None:
#         return HttpResponse("Erro ao gerar o PDF.", status=500)
#
#     # 5. Cria a resposta HTTP com o conteúdo do PDF (esta parte é igual)
#     response = HttpResponse(pdf_bytes, content_type='application/pdf')
#     response['Content-Disposition'] = 'attachment; filename="lista_pedidos_{}.pdf"'.format(
#         timezone.now().strftime('%Y%m%d_%H%M%S')
#     )
#
#     return response
#
#
# @login_required
# def exportar_pedidos_xlsx(request):
#     """
#     Gera um arquivo .xlsx (Excel moderno) da lista de pedidos,
#     aplicando os mesmos filtros da ListView.
#     """
#
#     # 1. Reutiliza a lógica de filtragem da PedidoListView
#     list_view = PedidoListView()
#     list_view.request = request
#     queryset = list_view.get_queryset()
#
#     # 2. Prepara a resposta HTTP para Excel (.xlsx)
#     response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
#     filename = f"lista_pedidos_{timezone.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
#     response['Content-Disposition'] = f'attachment; filename="{filename}"'
#
#     # 3. Cria o Workbook e seleciona a Planilha ativa
#     wb = openpyxl.Workbook()
#     ws = wb.active
#     ws.title = 'Pedidos'
#
#     # 4. Escreve o Cabeçalho da Planilha
#     columns = ['Nº Pedido', 'Data', 'Cliente', 'CPF Cliente', 'Vendedor', 'Valor Total (R$)']
#     ws.append(columns)
#
#     # Aplica negrito ao cabeçalho (opcional)
#     for cell in ws[1]:  # ws[1] pega a primeira linha
#         cell.font = Font(bold=True)
#
#     # Define formatação para colunas (opcional, mas melhora a visualização)
#     ws.column_dimensions['A'].width = 25  # Numero do Pedido
#     ws.column_dimensions['B'].width = 18  # Data
#     ws.column_dimensions['C'].width = 35  # Cliente
#     ws.column_dimensions['D'].width = 18  # CPF
#     ws.column_dimensions['E'].width = 25  # Vendedor
#     ws.column_dimensions['F'].number_format = 'R$ #,##0.00'  # Valor Total
#     ws.column_dimensions['F'].width = 18
#
#     # 5. Escreve os Dados dos Pedidos
#     for pedido in queryset:
#         # Cria uma lista com os dados da linha
#         row_data = [
#             pedido.numero,
#             pedido.data_hora.replace(tzinfo=None),  # openpyxl prefere datetime 'naive'
#             pedido.cliente.nome,
#             pedido.cliente.cpf,
#             pedido.vendedor.get_full_name() or pedido.vendedor.username,
#             pedido.valor  # openpyxl lida bem com Decimal para formato monetário
#         ]
#         ws.append(row_data)
#
#     # 6. Salva o Workbook na resposta HTTP
#     wb.save(response)
#     return response