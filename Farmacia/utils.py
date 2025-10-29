from io import BytesIO  # Para manipular o PDF em memória
from django.template.loader import get_template
from xhtml2pdf import pisa  # A biblioteca de conversão principal
from django.shortcuts import render
from django.http import HttpResponse
from django.utils import timezone
from .models import Cliente, Medicamento
from django.contrib.auth import get_user_model

import openpyxl
from openpyxl.styles import Font

def render_to_pdf(template_src, context_dict={}):
    """
    Renderiza um template Django para PDF usando xhtml2pdf.
    Retorna os bytes do PDF ou None se houver erro.
    """
    template = get_template(template_src)
    html = template.render(context_dict)
    result = BytesIO()  # Cria um buffer em memória para receber o PDF

    # Converte o HTML para PDF
    pdf = pisa.pisaDocument(BytesIO(html.encode("UTF-8")), result)

    # Retorna os bytes do PDF se a conversão foi bem-sucedida
    if not pdf.err:
        return result.getvalue()

    # Loga o erro em um cenário real
    print(f"Erro ao gerar PDF com xhtml2pdf: {pdf.err}")
    return None

User = get_user_model()


# --- RENDERIZADOR 1: HTML ---
def render_relatorio_html(request, itens_relatorio, resumo, filtros):
    """Renderiza o relatório como uma página HTML."""

    # Prepara o contexto completo para a página HTML
    context = {
        'itens_relatorio': itens_relatorio,
        'resumo': resumo,
        'filtros': filtros.to_dict_for_template(),  # Precisamos criar esta função
        'clientes': Cliente.objects.all().order_by('nome'),
        'medicamentos': Medicamento.objects.all().order_by('nome'),
        'vendedores': User.objects.filter(is_active=True).order_by('username'),
    }

    return render(request, 'farmacia/relatorio_cliente_medicamento.html', context)


# --- RENDERIZADOR 2: PDF ---
def render_relatorio_pdf(request, itens_relatorio, resumo, filtros):
    """Renderiza o relatório como um arquivo PDF para download."""

    context = {
        'itens_relatorio': itens_relatorio,
        'resumo': resumo,
        'filtros_aplicados': request.GET.dict(),
        'data_exportacao': timezone.now()
    }

    # Você precisará criar este template PDF (pode copiar do nosso exemplo anterior)
    print("context:\n ", context)
    pdf_bytes = render_to_pdf('farmacia/pedido_pdf_template.html', context)

    if pdf_bytes is None:
        return HttpResponse("Erro ao gerar o PDF.", status=500)

    response = HttpResponse(pdf_bytes, content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="pedido_pdf_template.pdf"'
    return response


# --- RENDERIZADOR 3: XLSX (EXCEL) ---
def render_relatorio_xlsx(request, itens_relatorio, resumo, filtros):
    """Renderiza o relatório como um arquivo XLSX (Excel) para download."""

    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    filename = f"relatorio_cliente_medicamento_{timezone.now().strftime('%Y%m%d')}.xlsx"
    response['Content-Disposition'] = f'attachment; filename="{filename}"'

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = 'Relatório'

    # Cabeçalho
    columns = [
        'Cliente', 'CPF', 'Medicamento', 'Tipo de med.',
        'Quantidade Total Vendida', 'Vendedor','Valor Total(R$)'
    ]
    ws.append(columns)
    for cell in ws[1]: cell.font = Font(bold=True)

    # Dados
    print("Relatorio", itens_relatorio)
    for item in itens_relatorio:
        row_data = [
            item.cliente_nome,
            item.cliente_cpf,
            item.medicamento_nome,
            # item.medicamento.dosagem,
            item.medicamento_tipo_venda,
            item.vendedor_nome,
            item.quantidade,
            item.valor_total
        ]
        ws.append(row_data)

    for col in ws.columns:
        max_length = 0
        column_letter = col[0].column_letter  # Pega a letra da coluna (ex: 'A')

        # Iterar por todas as células da coluna
        for cell in col:
            try:
                # Verifica o comprimento do valor da célula como string
                if len(str(cell.value)) > max_length:
                    max_length = len(str(cell.value))
            except:
                pass

        # Ajusta a largura da coluna para o comprimento máximo encontrado
        # Adicionei + 2 para dar uma pequena margem
        adjusted_width = (max_length + 2)
        ws.column_dimensions[column_letter].width = adjusted_width

    wb.save(response)
    return response