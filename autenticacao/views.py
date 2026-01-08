from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.models import User
from .utils import fields_are_empty, password_is_valid
from django.contrib import auth, messages
from .utils import email_html
from .models import Ativacao

import secrets

def cadastro(request):
    # Se o usuário já estiver logado, ele nem vê a página, vai direto para os pacientes
    if request.user.is_authenticated:
        return redirect('pacientes')
    
    if request.method == 'GET':
        return render(request, 'cadastro.html')
    
    elif request.method == 'POST':
        username = request.POST.get('usuario')
        email = request.POST.get('email')
        senha = request.POST.get('senha')
        confirmar_senha = request.POST.get('confirmar_senha')

        # Criamos o dicionário para reutilizar nos erros
        dados_preenchidos = {'username': username, 'email': email}

        # 1. Verifica campos vazios (Passamos os nomes amigáveis para o usuário)
        if fields_are_empty(request, Usuario=username, Email=email, Senha=senha, Confirmacao=confirmar_senha):
            return render(request, 'cadastro.html', dados_preenchidos)

        # 2. Verifica regras de senha
        if not password_is_valid(request, senha, confirmar_senha):
            return render(request, 'cadastro.html', dados_preenchidos)

        # 3. Verifica se o usuário já existe
        if User.objects.filter(username=username).exists():
            messages.error(request, 'Este nome de usuário já está em uso.')
            return render(request, 'cadastro.html', dados_preenchidos)

        # 4. Se tudo deu certo, salva!
        try:
            user = User.objects.create_user(username=username, email=email, password=senha)
            user.is_active = True # em produção fica False
            user.save()

            # 1. Gerar um token único de 64 caracteres
            token = secrets.token_hex(32)

            # 2. Salvar o token no seu model Ativacao
            ativacao = Ativacao(token=token, user=user)
            ativacao.save()

            # 3. Criar o link real com o token
            link_ativacao = f"http://127.0.0.1:8000/auth/ativar/{token}"
            
            # 4. Enviar o e-mail usando sua função utils
            email_html(
                'emails/cadastro_confirmado.html', 
                'Ative sua conta - NutriLab', 
                [email], 
                username=username, 
                link_ativacao=link_ativacao
            )
            messages.success(request, 'Cadastro realizado com sucesso! Verifique seu console.')
            return redirect('/auth/logar/') 

        except Exception as e:
            # Se der algum erro técnico no salvamento (ex: banco fora do ar)
            print(f"Erro ao salvar: {e}")
            messages.error(request, 'Erro interno ao criar usuário.')
            return render(request, 'cadastro.html', dados_preenchidos)
        
    return render(request, 'cadastro.html')

def logar(request):
    # Se o cara já está logado, tira ele daqui!
    if request.user.is_authenticated:
        return redirect('/')
    
    if request.method == "GET":
        return render(request, 'logar.html')
    elif request.method == "POST":
        username = request.POST.get('usuario')
        senha = request.POST.get('senha')

        usuario = auth.authenticate(request, username=username, password=senha)

        if not usuario:
            messages.error(request, 'Usuario ou senha inválidos')
            return redirect('logar')
        else:
            auth.login(request, usuario)
            return redirect('pacientes')
        
def sair(request):
    auth.logout(request)
    return redirect('/auth/logar')     

def ativar_conta(request, token):
    token = get_object_or_404(Ativacao, token=token)
    if token.ativo:
        messages.warning(request, 'Essa token já foi usado')
        return redirect('/auth/logar')
    user = User.objects.get(username=token.user.username)
    user.is_active = True
    user.save()
    token.ativo = True
    token.save()
    messages.success(request, 'Conta ativa com sucesso')
    return redirect('/auth/logar')