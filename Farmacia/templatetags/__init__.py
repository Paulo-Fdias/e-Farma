from django import template
### ESSES CALCULOS SÓ SERVEM PARA OS TEMPLATES, E SERÃO UTILIZADOS APENAS NELES ESPECIFICAMENTE PARA FILTROS.
### OUTRO CALCULOS CENTRAIS E MAIS COMPLEXOS DEVEM SER CRIADO UTILIZANDO @PROPERTY NO MODEL.PY
from django import template

register = template.Library()


@register.filter
def mul(value, arg):
    """Multiplica dois valores"""
    try:
        return float(value) * float(arg)
    except (ValueError, TypeError):
        return 0

@register.filter
def div(value, arg):
    """Divide dois valores"""
    try:
        return float(value) / float(arg)
    except (ValueError, TypeError, ZeroDivisionError):
        return 0