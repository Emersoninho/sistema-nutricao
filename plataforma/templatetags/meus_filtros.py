from django import template

register = template.Library()

@register.filter(name='apenas_numeros')
def apenas_numeros(value):
    if not value:
        return ""
    # Retorna apenas o que for número, removendo ( ) - e espaços
    return "".join(filter(str.isdigit, str(value)))