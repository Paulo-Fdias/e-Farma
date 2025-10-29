"""
Serviços de Relatório para o sistema e-Farma
Implementação seguindo princípios SOLID:
- S: Single Responsibility - Cada classe tem uma responsabilidade específica
- O: Open/Closed - Pode ser estendido sem modificar código existente  
- L: Liskov Substitution - Classes derivadas podem substituir as base
- I: Interface Segregation - Interfaces específicas ao invés de uma geral
- D: Dependency Inversion - Depende de abstrações, não de concretizações
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import List, Dict, Any, Optional
from datetime import datetime, date
from django.db.models import QuerySet
from django.utils import timezone

from .models import Cliente, Medicamento, Pedido, ItemPedido
from datetime import datetime
# from .models import FiltroRelatorio # iremos mover as tabelas temporarias para models



@dataclass
class FiltroRelatorio:
    """
    Classe de dados para filtros do relatório.
    Principio: Single Responsibility - apenas armazena dados de filtro
    """
    data_inicio: Optional[date] = None
    data_fim: Optional[date] = None
    cliente_id: Optional[int] = None
    medicamento_id: Optional[int] = None
    vendedor_id: Optional[int] = None
    valor_minimo: Optional[float] = None
    valor_maximo: Optional[float] = None

    def to_dict_for_template(self):
        # Cria dicionário com valores prontos para o template HTML.
        return {
            'data_inicio': self.data_inicio.strftime('%Y-%m-%d') if self.data_inicio else '',
            'data_fim': self.data_fim.strftime('%Y-%m-%d') if self.data_fim else '',
            'cliente_id': str(self.cliente_id) if self.cliente_id else '',
            'medicamento_id': str(self.medicamento_id) if self.medicamento_id else '',
            'vendedor_id': str(self.vendedor_id) if self.vendedor_id else '',
            'valor_minimo': str(self.valor_minimo) if self.valor_minimo else '',
            'valor_maximo': str(self.valor_maximo) if self.valor_maximo else '',
        }


@dataclass
class ItemRelatorio:
    """
    Classe de dados para um item do relatório.
    Principio: Single Responsibility - apenas representa um item de relatório
    """
    cliente_nome: str
    cliente_cpf: str
    cliente_telefone: str
    cliente_email: str
    medicamento_nome: str
    medicamento_dosagem: str
    medicamento_tipo_venda: str
    quantidade: int
    preco_unitario: float
    valor_total: float
    data_pedido: datetime
    numero_pedido: str
    vendedor_nome: str
    # receita_numero: Optional[str] = None


class IRelatorioService(ABC):
    """
    Interface para serviços de relatório.
    Principio: Interface Segregation - interface específica para relatórios
    """
    
    @abstractmethod
    def gerar_relatorio_cliente_medicamento(self, filtros: FiltroRelatorio) -> List[ItemRelatorio]:
        """Gera relatório de clientes e medicamentos"""
        pass
    
    @abstractmethod
    def obter_resumo_relatorio(self, itens: List[ItemRelatorio]) -> Dict[str, Any]:
        """Obtém resumo estatístico do relatório"""
        pass


class RelatorioQueryBuilder:
    """
    Construtor de queries para relatórios.
    Principio: Single Responsibility - apenas constrói queries
    """
    
    def __init__(self):
        self.base_query = ItemPedido.objects.select_related(
            'pedido__cliente',
            'pedido__vendedor', 
            # 'pedido__receita',
            'medicamento',
            'medicamento__tipo_venda'
        )
    
    def aplicar_filtros(self, filtros: FiltroRelatorio) -> QuerySet:
        """Aplica filtros à query base"""
        query = self.base_query
        
        if filtros.data_inicio:
            query = query.filter(pedido__data_hora__date__gte=filtros.data_inicio)
        
        if filtros.data_fim:
            query = query.filter(pedido__data_hora__date__lte=filtros.data_fim)
        
        if filtros.cliente_id:
            query = query.filter(pedido__cliente_id=filtros.cliente_id)
        
        if filtros.medicamento_id:
            query = query.filter(medicamento_id=filtros.medicamento_id)
        
        if filtros.vendedor_id:
            query = query.filter(pedido__vendedor_id=filtros.vendedor_id)
        
        if filtros.valor_minimo:
            query = query.filter(pedido__valor__gte=filtros.valor_minimo)
        
        if filtros.valor_maximo:
            query = query.filter(pedido__valor__lte=filtros.valor_maximo)
        
        return query.order_by('pedido__data_hora', 'pedido__cliente__nome')


class RelatorioDataMapper:
    """
    Mapeador de dados do banco para objetos de relatório.
    Principio: Single Responsibility - apenas mapeia dados
    """
    
    def mapear_item_pedido_para_relatorio(self, item_pedido: ItemPedido) -> ItemRelatorio:
        """Mapeia um ItemPedido para ItemRelatorio"""
        return ItemRelatorio(
            cliente_nome=item_pedido.pedido.cliente.nome,
            cliente_cpf=item_pedido.pedido.cliente.cpf,
            cliente_telefone=item_pedido.pedido.cliente.telefone or '',
            cliente_email=item_pedido.pedido.cliente.email or '',
            medicamento_nome=item_pedido.medicamento.nome,
            medicamento_dosagem=item_pedido.medicamento.dosagem or '',
            medicamento_tipo_venda=item_pedido.medicamento.tipo_venda.descricao,
            quantidade=item_pedido.quantidade,
            preco_unitario=float(item_pedido.medicamento.preco),
            valor_total=float(item_pedido.medicamento.preco * item_pedido.quantidade),
            data_pedido=item_pedido.pedido.data_hora,
            numero_pedido=item_pedido.pedido.numero,
            vendedor_nome=item_pedido.pedido.vendedor.first_name or item_pedido.pedido.vendedor.username,
            # receita_numero=item_pedido.pedido.receita.numero_receita if item_pedido.pedido.receita else None
        )


class RelatorioCalculadorEstatisticas:
    """
    Calculador de estatísticas do relatório.
    Principio: Single Responsibility - apenas calcula estatísticas
    """
    
    def calcular_resumo(self, itens: List[ItemRelatorio]) -> Dict[str, Any]:
        """Calcula resumo estatístico dos itens"""
        if not itens:
            return self._resumo_vazio()
        
        valor_total = sum(item.valor_total for item in itens)
        quantidade_total = sum(item.quantidade for item in itens)
        clientes_unicos = len(set(item.cliente_cpf for item in itens))
        medicamentos_unicos = len(set(item.medicamento_nome for item in itens))
        
        return {
            'total_itens': len(itens),
            'valor_total': valor_total,
            'valor_medio_por_item': valor_total / len(itens) if itens else 0,
            'quantidade_total_medicamentos': quantidade_total,
            'total_clientes_distintos': clientes_unicos,
            'total_medicamentos_distintos': medicamentos_unicos,
            'periodo_inicio': min(item.data_pedido for item in itens).date() if itens else None,
            'periodo_fim': max(item.data_pedido for item in itens).date() if itens else None,
        }
    
    def _resumo_vazio(self) -> Dict[str, Any]:
        """Retorna resumo para lista vazia"""
        return {
            'total_itens': 0,
            'valor_total': 0,
            'valor_medio_por_item': 0,
            'quantidade_total_medicamentos': 0,
            'total_clientes_distintos': 0,
            'total_medicamentos_distintos': 0,
            'periodo_inicio': None,
            'periodo_fim': None,
        }


class RelatorioClienteMedicamentoService(IRelatorioService):
    """
    Serviço principal para geração de relatórios cliente-medicamento.
    Principio: Dependency Inversion - depende de abstrações (query builder, mapper, etc)
    Principio: Open/Closed - pode ser estendido sem modificação
    """
    
    def __init__(self):
        self.query_builder = RelatorioQueryBuilder()
        self.data_mapper = RelatorioDataMapper()
        self.calculador_estatisticas = RelatorioCalculadorEstatisticas()
    
    def gerar_relatorio_cliente_medicamento(self, filtros: FiltroRelatorio) -> List[ItemRelatorio]:
        """
        Gera relatório completo de clientes e medicamentos.
        Principio: Single Responsibility - apenas coordena a geração do relatório
        """
        # Obter dados filtrados
        query = self.query_builder.aplicar_filtros(filtros)
        
        # Mapear para objetos de relatório
        itens_relatorio = []
        for item_pedido in query:
            item_relatorio = self.data_mapper.mapear_item_pedido_para_relatorio(item_pedido)
            itens_relatorio.append(item_relatorio)
        
        return itens_relatorio
    
    def obter_resumo_relatorio(self, itens: List[ItemRelatorio]) -> Dict[str, Any]:
        """Obtém resumo estatístico do relatório"""
        return self.calculador_estatisticas.calcular_resumo(itens)


class RelatorioServiceFactory:
    """
    Factory para criar serviços de relatório.
    Principio: Dependency Inversion - fornece abstrações ao invés de implementações concretas
    """
    
    @staticmethod
    def criar_servico_cliente_medicamento() -> IRelatorioService:
        """Cria instância do serviço de relatório cliente-medicamento"""
        return RelatorioClienteMedicamentoService()


def criar_filtros_pela_requisicao(request_get):
    """Cria objeto FiltroRelatorio a partir dos parâmetros GET (dicionário request.GET)"""
    filtros = FiltroRelatorio()

    data_inicio = request_get.get('data_inicio')
    if data_inicio:
        try:
            filtros.data_inicio = datetime.strptime(data_inicio, '%Y-%m-%d').date()
        except ValueError: pass

    data_fim = request_get.get('data_fim')
    if data_fim:
        try:
            filtros.data_fim = datetime.strptime(data_fim, '%Y-%m-%d').date()
        except ValueError: pass

    cliente_id = request_get.get('cliente_id')
    if cliente_id:
        try:
            filtros.cliente_id = int(cliente_id)
        except ValueError: pass

    medicamento_id = request_get.get('medicamento_id')
    if medicamento_id:
        try:
            filtros.medicamento_id = int(medicamento_id)
        except ValueError: pass

    vendedor_id = request_get.get('vendedor_id')
    if vendedor_id:
        try:
            filtros.vendedor_id = int(vendedor_id)
        except ValueError: pass

    valor_minimo = request_get.get('valor_minimo')
    if valor_minimo:
        try:
            filtros.valor_minimo = float(valor_minimo)
        except ValueError: pass

    valor_maximo = request_get.get('valor_maximo')
    if valor_maximo:
        try:
            filtros.valor_maximo = float(valor_maximo)
        except ValueError: pass

    return filtros