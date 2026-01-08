import re

from django.contrib import messages
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from django.conf import settings

def password_is_valid(request, password, confirm_password):
    # Dicionário de regras para facilitar a leitura
    rules = [
        (len(password) < 6, 'Sua senha deve conter 6 ou mais caracteres'),
        (password != confirm_password, 'As senhas não coincidem!'),
        (not re.search('[A-Z]', password), 'Sua senha não contém letras maiúsculas'),
        (not re.search('[a-z]', password), 'Sua senha não contém letras minúsculas'),
        (not re.search('[0-9]', password), 'Sua senha não contém números'),
    ]

    for condition, error_message in rules:
        if condition:
            messages.error(request, error_message)
            return False

    return True

def fields_are_empty(request, **kwargs):
    for key, value in kwargs.items():
        if len(value.strip()) == 0:
            messages.error(request, f"O campo {key} não pode estar vazio.")
            return True
    return False



def email_html(path_template: str, assunto: str, para: list, **kwargs) -> dict:
    
    html_content = render_to_string(path_template, kwargs)
    text_content = strip_tags(html_content)

    email = EmailMultiAlternatives(assunto, text_content, settings.EMAIL_HOST_USER, para)

    email.attach_alternative(html_content, "text/html")
    email.send()
    return {'status': 1}