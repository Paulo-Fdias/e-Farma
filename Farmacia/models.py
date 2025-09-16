from django.db import models
from django.utils.translation import gettext_lazy as _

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
        verbose_name_plural = _("Tipos de Venda")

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