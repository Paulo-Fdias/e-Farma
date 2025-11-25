from django.db import models
from django.utils.translation import gettext_lazy as _
from django.conf import settings
from django.core.validators import FileExtensionValidator#valida se o formato do arquivo é válido

# Classe para a tabela TipoVenda
class TipoVenda(models.Model):
    # O Django cria o campo 'id' (id_tipo_venda) automaticamente como chave primária.
    
    # CharField para armazenar a descrição do tipo de venda.
    # unique=True para garantir que não haja tipos de venda duplicados.
    descricao = models.CharField(
        max_length=150,
        unique=True,
        verbose_name="Descrição do Tipo de Venda",
        help_text="Ex: Venda Livre, Receita Simples, Receita Controlada"
    )

    #Classe meta é um contêiner dentro do model para fornecer metadados configurando o comportamento do modelo
    class Meta:
        ordering = ['descricao']
        verbose_name = _("Tipo de Venda")

    def __str__(self):
        # Define a representação em texto do objeto.
        return self.descricao

# Classe para a tabela Medicamento
class Medicamento(models.Model):
    # O Django cria o campo 'id' (id_medicamento) automaticamente.
    
    nome = models.CharField(
        max_length=200,
        verbose_name="Nome do Medicamento"
    )

    # NOVO CAMPO ADICIONADO PARA DOSAGE
    dosagem = models.CharField(
        max_length=50,
        verbose_name="Dosagem",
        help_text="Ex: 500mg, 10mg/mL, 25mcg",
        blank=True,
        null=True
    )

    # PositiveIntegerField para quantidade em estoque, não permite valores negativos.
    quantidade = models.PositiveIntegerField(
        default=0,
        verbose_name="Quantidade em Estoque"
    )

    # DecimalField é o tipo correto para valores monetários.
    preco = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        verbose_name="Preço (R$)"
    )

    # Campo para data de validade do medicamento
    data_vencimento = models.DateField(
        null=True,
        blank=True,
        verbose_name="Data de Vencimento",
        help_text="Data em que o medicamento vence"
    )

    # --- Relacionamento com TipoVenda ---
    # ForeignKey cria a coluna 'tipo_venda_id' na tabela de medicamentos.
    tipo_venda = models.ForeignKey(
        TipoVenda,
        # on_delete=models.PROTECT impede que um tipo de venda seja excluído
        # se houver medicamentos associados a ele.
        on_delete=models.PROTECT,
        verbose_name="Tipo de Venda",
    )

    class Meta:
        ordering = ['nome']
        verbose_name = _("Medicamento")

    def __str__(self):
        return f"{self.nome}"
    
    def is_vencido(self):
        """Verifica se o medicamento está vencido"""
        from django.utils import timezone
        if not self.data_vencimento:
            return False
        return timezone.now().date() > self.data_vencimento
    
    def dias_para_vencimento(self):
        """Retorna quantos dias faltam para o vencimento"""
        from django.utils import timezone
        if not self.data_vencimento:
            return None
        return (self.data_vencimento - timezone.now().date()).days
    
    def is_proximo_vencimento(self, dias=30):
        """Verifica se o medicamento está próximo ao vencimento"""
        dias_restantes = self.dias_para_vencimento()
        if dias_restantes is None:
            return False
        return 0 <= dias_restantes <= dias
    
    def get_status_validade(self):
        """Retorna status da validade do medicamento"""
        if not self.data_vencimento:
            return "sem_validade"
        
        if self.is_vencido():
            return "vencido"
        
        dias_restantes = self.dias_para_vencimento()
        if dias_restantes <= 7:
            return "vence_em_breve"
        elif dias_restantes <= 30:
            return "proximo_vencimento"
        else:
            return "valido"
    
# Classe para a tabela Cliente
class Cliente(models.Model):
    nome = models.CharField(
    max_length=255, 
    verbose_name="Nome Completo"
    )
    cpf = models.CharField(
        max_length=14, 
        unique=True, 
        verbose_name="CPF",
        help_text="Formato: 000.000.000-00"
    )
    telefone = models.CharField(
        max_length=20, 
        blank=True, 
        null=True, 
        verbose_name="Telefone"
    )
    email = models.EmailField(
        blank=True, 
        null=True, 
        verbose_name="E-mail"
    )
    dtNascimento = models.DateField(
        verbose_name="Data Nascimento",
    )
    

    class Meta:
        ordering = ['nome']
        verbose_name = "Cliente"

    def __str__(self):
        return self.nome

#função para salvamento dinamico das receitas.
def caminho_upload_receita(instance, filename):
    # Salva o arquivo em uma pasta com o ID da própria receita para garantir que seja único.
    # O 'instance.id' só estará disponível após o primeiro salvamento.
    # return f'receitas/{instance.id}/{filename}'
    print(instance)
    print(filename)
    print("numero receita"+instance.numero_receita)
    print(type(instance))
    print(instance.id)

    # cpf_cliente = getattr(instance, '_cpf', 'sem-cpf')
    # numero_pedido = getattr(instance, '_pedido_numero', 'sem-pedido')
    return f'receitas/{instance.numero_receita}/{filename}.jpg'

    # return f'receitas/{cpf_cliente}/{numero_pedido}/{filename}'
    #OLD
    # cpf_cliente = instance.cliente.cpf
    # return f'receitas/{cpf_cliente}/{instance.id}/{filename}'

    # 'instance' é o objeto do modelo que está sendo salvo (no caso, um Pedido). serve pra recuperar os dados de tudo
    # 'filename' é o nome original do arquivo
    #
    # numero_pedido = instance.numero
    # Retorna o caminho final do arquivo. Ex: receitas/12345678900/PEDIDO-2025-01/receita.jpg
# Classe para a tabela Receita
class Receita(models.Model):
    numero_receita = models.CharField(
        max_length=100,
        # unique=True,
        verbose_name="Código/Número da Receita",
        help_text="Número de controle ou identificador único da receita.")
    # ) TROCANDO POR NUMERO PEDIDO. PELOMENOS POR ENQUANTO
    # numero_receita = models.CharField(
    #     max_length=255,
    #     # unique=True,
    #     verbose_name="Numero do pedido associado"
    # )
    # # medicamento = models.CharField( #Ver com claudio
    #     max_length=255,
    #     verbose_name="medicamento associado"
    # )

    nome_medico = models.CharField(
        max_length=255,
        verbose_name="Nome do Médico"
    )
    crm = models.CharField(
        max_length=20,
        verbose_name="CRM do Médico",
        help_text="Conselho Regional de Medicina (Ex: 123456/SP)"
    )
    data_emissao = models.DateField(
        verbose_name="Data de Emissão da Receita"
    )
    arquivo_receita = models.FileField(
        upload_to=caminho_upload_receita,
        # upload_to='receita/',
        verbose_name="Arquivo da Receita (Scan/Foto)",
        help_text="Anexe a imagem ou PDF da receita.",
        validators=[FileExtensionValidator(allowed_extensions=['pdf', 'jpg', 'png'])],
        blank=True,
        null=True
    )

    class Meta:
        ordering = ['-data_emissao']
        verbose_name = "Receita Médica"

    def __str__(self):
        return f"Receita {self.numero_receita} - Dr(a). {self.nome_medico}"

# Classe para a tabela Vendedor ##Vendedor é o USER logado
# class Vendedor(models.Model):
#     nome = models.CharField(
#     max_length=255,
#     verbose_name="Nome completo do vendedor"
#     )
#     cpf = models.CharField(
#         max_length=14,
#         unique=True,
#         verbose_name="CPF",
#         help_text="Formato: 000.000.000-00"
#     )
#     telefone = models.CharField(
#         max_length=20,
#         blank=True,
#         null=True,
#         verbose_name="Telefone"
#     )
#     email = models.EmailField(
#         blank=True,
#         null=True,
#         verbose_name="E-mail"
#     )




# Classe para a tabela Pedido
class Pedido(models.Model):
    numero = models.CharField(
        max_length=50,
        unique=True,
        verbose_name="Número do Pedido"
    )
    data_hora = models.DateTimeField(
        auto_now_add=True, 
        verbose_name="Data e Hora do Pedido"
    )
    # --- Relacionamento com Receita ---
    # Se pá tem de mover para ITEMPEDIDO
    # receita = models.OneToOneField(
    #     Receita,
    #     on_delete=models.SET_NULL,
    #     verbose_name="Receita Associada",
    #     null=True,
    #     blank=True,
    # )

    # --- Relacionamento com Cliente ---
    cliente = models.ForeignKey(
        Cliente,
        # Se um cliente for excluído, todos os seus pedidos também serão.
        on_delete=models.CASCADE,
        verbose_name="Cliente"
    )


    # Aponta para o modelo de usuário que está logado (seu CustomUser)
    vendedor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,  # Usamos PROTECT para não perder o histórico de vendas
        verbose_name="Vendedor"
    )
    # -----------------------

    valor = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        verbose_name="Valor total do pedido (R$)"
    )
    endereco = models.CharField(
        max_length=255,
        verbose_name="Endereco de Entrega",
        null=True
    )


    class Meta:
        # Ordena os pedidos dos mais recentes para os mais antigos
        ordering = ['-data_hora']
        verbose_name = "Pedido"

    def __str__(self):
        # Formata a data para exibição no usuario admin
        data_formatada = self.data_hora.strftime('%d/%m/%Y %H:%M:%S')
        vendedor_nome = self.vendedor.get_full_name() or self.vendedor.username or self.vendedor.nome
        return f"Pedido {self.numero} - {vendedor_nome} - {self.cliente.nome} ({data_formatada})"

# Classe para a tabela ItemPedido
class ItemPedido(models.Model):
    # Esta tabela não precisa de um 'id' próprio, pois a combinação de
    # pedido e medicamento já é única. O Django, no entanto, cria um por padrão.

    quantidade = models.PositiveIntegerField(
        verbose_name="Quantidade"
        )

    # --- Relacionamentos com Pedido e Medicamento ---
    pedido = models.ForeignKey(
        Pedido,
        # Se o pedido for excluído, o item do pedido também será.
        on_delete=models.CASCADE,
        verbose_name="Pedido"
    )
    medicamento = models.ForeignKey(
        Medicamento,
        # Impede que um medicamento seja excluído se ele estiver em um pedido.
        on_delete=models.PROTECT,
        verbose_name="Medicamento"
    )

    receita = models.ForeignKey(
        Receita,
        on_delete=models.SET_NULL,
        verbose_name="Receita Associada",
        null=True,
        blank=True,
    )
    
    @property # campos calculados para o valor dinamico da receita
    def subtotal(self):
        return self.medicamento.preco * self.quantidade

    class Meta:
        verbose_name = "Item do Pedido"
        # Garante que um mesmo medicamento não pode ser adicionado duas vezes no mesmo pedido.
        unique_together = ('pedido', 'medicamento')

    def __str__(self):
        return f"{self.quantidade}x {self.medicamento.nome}"


# Importar modelos de notificações
from .notification_models import InternalNotification