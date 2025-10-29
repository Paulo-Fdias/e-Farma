from io import BytesIO  # Para manipular o PDF em memória
from django.template.loader import get_template
from xhtml2pdf import pisa  # A biblioteca de conversão principal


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