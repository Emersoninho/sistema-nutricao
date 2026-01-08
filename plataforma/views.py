from django.shortcuts import render, redirect, reverse, get_object_or_404 # Importe reverse
from django.http import HttpResponse, JsonResponse
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import Pacientes, DadosPaciente, Refeicao, Opcao
from datetime import datetime
from django.views.decorators.csrf import csrf_exempt
from .models import Pacientes, Refeicao, Opcao
from django.template.loader import get_template
from xhtml2pdf import pisa
from io import BytesIO
from django.conf import settings
from PIL import Image, ImageOps
from io import BytesIO
from django.core.files.base import ContentFile
from django.core.mail import EmailMessage


import os

@login_required(login_url='/auth/logar/')
def pacientes(request):
    if request.method == 'GET':
        # Buscamos os pacientes para listar na tela
        pacientes_list = Pacientes.objects.filter(nutri=request.user)
        return render(request, 'pacientes.html', {'pacientes': pacientes_list})
    
    elif request.method == 'POST':
        nome = request.POST.get('nome')
        sexo = request.POST.get('sexo')
        idade = request.POST.get('idade')
        email = request.POST.get('email')
        telefone = request.POST.get('telefone')
        foto = request.FILES.get('foto') # CAPTURANDO A FOTO:

        # 1. Verificação simplificada de campos vazios
        if not all([nome, sexo, idade, email, telefone]):
            messages.error(request, 'Preencha todos os campos')
            return redirect(reverse('pacientes')) # Usa o name da URL

        # 2. Validação de idade
        if not idade.isnumeric():
            messages.error(request, 'Digite uma idade válida')
            return redirect(reverse('pacientes'))

        # 3. Verificação de e-mail duplicado
        if Pacientes.objects.filter(email=email).exists():
            messages.error(request, 'Já existe um paciente com este e-mail')
            return redirect(reverse('pacientes'))

        try:
            # 4. Criando o paciente no banco
            # Supondo que seu model tenha o campo nutricionista para vincular ao usuário logado
            pacientes = Pacientes(
                nome=nome,
                sexo=sexo,
                idade=idade,
                email=email,
                telefone=telefone,
                nutri=request.user, 
                foto=foto # SALVANDO A FOTO NO BANCO
            )
            pacientes.save()
            
            messages.success(request, 'Paciente cadastrado com sucesso!')
            return redirect(reverse('pacientes'))
            
        except Exception as e:
            # Imprimir o erro no terminal ajuda a debugar se algo der errado com o Pillow
            print(f"Erro: {e}")
            messages.error(request, 'Erro interno do sistema ao cadastrar.')
            return redirect(reverse('pacientes'))
        
@login_required(login_url='/auth/logar/')
def dados_paciente_listar(request):
    if request.method == 'GET':
        pacientes = Pacientes.objects.filter(nutri=request.user)
        return render(request, 'dados_paciente_listar.html', {'pacientes': pacientes})        

@login_required(login_url='/auth/logar/')
def dados_paciente(request, id):
    paciente = get_object_or_404(Pacientes, id=id)
    
    if not paciente.nutri == request.user:
        messages.error(request, 'Esse paciente não é seu')
        return redirect(reverse('pacientes'))
    
    if request.method == 'GET':
        dados_paciente = DadosPaciente.objects.filter(paciente=paciente).order_by('data') # Do mais antigo para o mais novo
        
        # Só calculamos se houver pelo menos um registro e o nutri definiu uma meta
        progresso = 0
        if dados_paciente.exists() and paciente.peso_meta:
            peso_inicial = dados_paciente.first().peso
            peso_atual = dados_paciente.last().peso
            meta = paciente.peso_meta

            # Lógica para emagrecimento (Peso Inicial > Meta)
            if peso_inicial > meta:
                total_a_perder = peso_inicial - meta
                perdido_ate_agora = peso_inicial - peso_atual
                # Evita divisão por zero e progresso negativo
                if total_a_perder > 0:
                    progresso = (perdido_ate_agora / total_a_perder) * 100
            
            # Lógica para ganho de massa (Peso Inicial < Meta)
            elif peso_inicial < meta:
                total_a_ganhar = meta - peso_inicial
                ganhou_ate_agora = peso_atual - peso_inicial
                if total_a_ganhar > 0:
                    progresso = (ganhou_ate_agora / total_a_ganhar) * 100

            # Garante que o progresso fique entre 0 e 100
        progresso = max(0, min(float(progresso), 100))

            # LÓGICA DO IMC
        imc = None
        imc_classe = ""
        if dados_paciente.exists():
            ultimo_dado = dados_paciente.last()
            # Fórmula: Peso / (Altura * Altura) -> Altura em metros
            altura_m = ultimo_dado.altura / 100
            imc = ultimo_dado.peso / (altura_m * altura_m)

            if imc < 18.5: imc_classe = "Abaixo do peso"
            elif imc < 25: imc_classe = "Peso normal"
            elif imc < 30: imc_classe = "Sobrepeso"
            else: imc_classe = "Obesidade"

        return render(request, 'dados_paciente.html', {
            'paciente': paciente, 
            'dados_paciente': dados_paciente.order_by('-data'), 
            'progresso': progresso,
            'imc': imc, # Variável enviada ao HTML
            'imc_classe': imc_classe # Variável enviada ao HTML
        })
        
    elif request.method == "POST":
        peso = request.POST.get('peso')
        altura = request.POST.get('altura')
        gordura = request.POST.get('gordura')
        musculo = request.POST.get('musculo')
        hdl = request.POST.get('hdl')
        ldl = request.POST.get('ldl')
        colesterol_total = request.POST.get('ctotal')
        trigliceridios = request.POST.get('trigliceridios')
        
        # --- NOVO: Capturar a meta do formulário ---
        peso_meta = request.POST.get('peso_meta')

        if len(peso.strip()) == 0 or len(altura.strip()) == 0 or len(gordura.strip()) == 0 or len(musculo.strip()) == 0:
            messages.error(request, 'Preencha todos os campos de Medidas (Peso, Altura, Gordura e Músculo)')
            return redirect(f'/dados_paciente/{id}/')

        try:
            # --- NOVO: Salvar a meta no objeto Paciente ---
            if peso_meta:
                paciente.peso_meta = peso_meta
                paciente.save() # Isso atualiza o banco de dados do Paciente

            dados = DadosPaciente(
                paciente=paciente,
                data=datetime.now(),
                peso=peso,
                altura=altura,
                percentual_gordura=gordura,
                percentual_musculo=musculo,
                colesterol_hdl=hdl,
                colesterol_ldl=ldl,
                colesterol_total=colesterol_total,
                trigliceridios=trigliceridios
            )
            dados.save()
            messages.success(request, 'Dados cadastrados com sucesso')
        except ValueError:
            messages.error(request, 'Erro: Certifique-se de usar apenas números e pontos.')
        
        return redirect(f'/dados_paciente/{id}/')
    
@login_required(login_url='/auth/logar/')
@csrf_exempt
def grafico_peso(request, id):
    paciente = Pacientes.objects.get(id=id)
    dados = DadosPaciente.objects.filter(paciente=paciente).order_by("data")
    
    pesos = [float(dado.peso) for dado in dados]
    # Em vez de range, vamos usar a data formatada (dia/mês)
    labels = [dado.data.strftime("%d/%m") for dado in dados]
    
    data = {'peso': pesos, 'labels': labels}
    return JsonResponse(data)    

def plano_alimentar_listar(request):
    if request.method == "GET":
        # Busca todos os pacientes do nutricionista logado
        pacientes = Pacientes.objects.filter(nutri=request.user)
        return render(request, 'plano_alimentar_listar.html', {'pacientes': pacientes})

def plano_alimentar(request, id):
    paciente = get_object_or_404(Pacientes, id=id)
    
    # Segurança: Verifica se o paciente é do nutri logado
    if not paciente.nutri == request.user:
        messages.error(request, 'Esse paciente não é seu')
        return redirect('/plano_alimentar_listar/')

    if request.method == "GET":
        # 1. Busca todas as refeições do paciente
        refeicoes = Refeicao.objects.filter(paciente=paciente).order_by('horario')
        
        # 2. Busca todas as opções de alimentos que pertencem a essas refeições
        # Usamos o __ em 'refeicao__paciente' para buscar pelo paciente da refeição
        opcoes = Opcao.objects.filter(refeicao__paciente=paciente)
        
        return render(request, 'plano_alimentar.html', {
            'paciente': paciente, 
            'refeicao': refeicoes, # Mantive o nome que você usou
            'opcoes': opcoes
        })    
    
def refeicao(request, id_paciente):
    paciente = get_object_or_404(Pacientes, id=id_paciente)
    
    if not paciente.nutri == request.user:
        messages.error(request, 'Esse paciente não é seu')
        return redirect('/dados_pacientes/') # Corrigi para a lista de pacientes caso não seja o dono

    if request.method == "POST":
        titulo = request.POST.get('titulo')
        horario = request.POST.get('horario')
        carboidratos = request.POST.get('carboidratos')
        proteinas = request.POST.get('proteinas')
        gorduras = request.POST.get('gorduras')

        # 1. PROTEÇÃO: Verifica se Título e Horário foram preenchidos
        if not titulo or not horario:
            messages.error(request, 'Preencha o título e o horário da refeição')
            return redirect(f'/plano_alimentar/{id_paciente}')

        # 2. PROTEÇÃO: Se os macros vierem vazios, define como 0 para não dar erro de número
        carboidratos = carboidratos if carboidratos else 0
        proteinas = proteinas if proteinas else 0
        gorduras = gorduras if gorduras else 0

        try:
            r1 = Refeicao(
                paciente=paciente,
                titulo=titulo,
                horario=horario,
                carboidratos=carboidratos,
                proteinas=proteinas,
                gorduras=gorduras
            )
            r1.save()
            messages.success(request, 'Refeição cadastrada')
        except Exception:
            messages.error(request, 'Erro interno do sistema')
            
        return redirect(f'/plano_alimentar/{id_paciente}') 

def opcao(request, id_paciente):
    if request.method == "POST":
        id_refeicao = request.POST.get('refeicao')
        imagem = request.FILES.get('imagem')
        descricao = request.POST.get('descricao')

        if imagem:
            img = Image.open(imagem)
            
            # Esta linha faz toda a mágica: ela lê o EXIF e rotaciona 
            # a imagem fisicamente, removendo a etiqueta de orientação.
            img = ImageOps.exif_transpose(img)
            
            # Converte para RGB (caso seja PNG ou tenha transparência) para evitar erro no JPEG
            if img.mode in ("RGBA", "P"):
                img = img.convert("RGB")

            output = BytesIO()
            img.save(output, format='JPEG', quality=90)
            output.seek(0)
            imagem = ContentFile(output.read(), name=imagem.name)

        opc = Opcao(refeicao_id=id_refeicao, imagem=imagem, descricao=descricao)
        opc.save()
        return redirect(f'/plano_alimentar/{id_paciente}')  

# Função de ajuda para encontrar as imagens no servidor/computador
def link_callback(uri, rel):
    """
    Converte as URIs do Django (Media e Static) em caminhos absolutos do sistema
    para que o xhtml2pdf consiga encontrar as imagens.
    """
    sUrl = settings.STATIC_URL      # Ex: /static/
    sRoot = settings.STATIC_ROOT    # Caminho no disco
    mUrl = settings.MEDIA_URL       # Ex: /media/
    mRoot = settings.MEDIA_ROOT     # Caminho no disco

    if uri.startswith(mUrl):
        path = os.path.join(mRoot, uri.replace(mUrl, ""))
    elif uri.startswith(sUrl):
        path = os.path.join(sRoot, uri.replace(sUrl, ""))
    else:
        return uri

    # Verifica se o arquivo existe
    if not os.path.isfile(path):
        return uri
    return path

def exportar_pdf(request, id_paciente):
    paciente = Pacientes.objects.get(id=id_paciente)
    refeicoes = Refeicao.objects.filter(paciente=paciente)
    
    dados = []
    for refeicao in refeicoes:
        opcoes = Opcao.objects.filter(refeicao=refeicao)
        dados.append({'refeicao': refeicao, 'opcoes': opcoes})

    contexto = {
        'paciente': paciente,
        'dados': dados,
        'MEDIA_ROOT': settings.MEDIA_ROOT, # Útil para depuração
    }

    template = get_template('exportar_pdf.html')
    html = template.render(contexto)
    
    result = BytesIO()
    # Adicionamos o link_callback aqui
    pdf = pisa.pisaDocument(BytesIO(html.encode("UTF-8")), result, link_callback=link_callback)
    
    if not pdf.err:
        response = HttpResponse(result.getvalue(), content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="plano_{paciente.nome}.pdf"'
        return response
    
    return HttpResponse("Erro ao gerar PDF", status=400)

@login_required(login_url='/auth/logar/')
def enviar_plano_email(request, id_paciente):
    paciente = get_object_or_404(Pacientes, id=id_paciente)
    
    # Segurança: Garante que o nutri só envie e-mail dos próprios pacientes
    if not paciente.nutri == request.user:
        messages.error(request, 'Acesso negado.')
        return redirect(reverse('pacientes'))

    # --- MESMA LÓGICA DO PDF ---
    refeicoes = Refeicao.objects.filter(paciente=paciente)
    dados = []
    for refeicao in refeicoes:
        opcoes = Opcao.objects.filter(refeicao=refeicao)
        dados.append({'refeicao': refeicao, 'opcoes': opcoes})

    contexto = {'paciente': paciente, 'dados': dados}
    template = get_template('exportar_pdf.html')
    html = template.render(contexto)
    
    result = BytesIO()
    # Gera o PDF na memória
    pisa.pisaDocument(BytesIO(html.encode("UTF-8")), result, link_callback=link_callback)
    pdf_content = result.getvalue()
    # ---------------------------

    try:
        # Criando o e-mail
        email = EmailMessage(
            subject=f"Plano Alimentar - {paciente.nome}",
            body=f"Olá {paciente.nome},\n\nSegue em anexo o seu plano alimentar personalizado.\n\nAtenciosamente,\nNutri Lab",
            from_email=settings.EMAIL_HOST_USER,
            to=[paciente.email],
        )

        # Anexando o PDF gerado acima
        email.attach(f'plano_{paciente.nome}.pdf', pdf_content, 'application/pdf')
        
        # Envia
        email.send()
        
        messages.success(request, f'Plano enviado com sucesso para {paciente.email}!')
    except Exception as e:
        print(f"Erro ao enviar: {e}")
        messages.error(request, 'Erro ao enviar o e-mail. Verifique as configurações de SMTP.')

    return redirect(f'/plano_alimentar/{id_paciente}')

@login_required(login_url='/auth/logar/')
def editar_paciente(request, id):
    paciente = get_object_or_404(Pacientes, id=id)

    # Segurança: Verifica se o paciente pertence ao nutri logado
    if not paciente.nutri == request.user:
        messages.error(request, 'Acesso negado.')
        return redirect(reverse('pacientes'))

    if request.method == "GET":
        return render(request, 'editar_paciente.html', {'paciente': paciente})

    elif request.method == "POST":
        nome = request.POST.get('nome')
        email = request.POST.get('email')
        telefone = request.POST.get('telefone')
        idade = request.POST.get('idade')
        sexo = request.POST.get('sexo')

        # Atualizando os campos
        paciente.nome = nome
        paciente.email = email
        paciente.telefone = telefone
        paciente.idade = idade
        paciente.sexo = sexo

        # Se o nutri enviou uma foto nova, nós atualizamos
        foto = request.FILES.get('foto')
        if foto:
            paciente.foto = foto

        paciente.save()
        messages.success(request, 'Dados do paciente atualizados com sucesso!')
        return redirect(reverse('pacientes'))
    
@login_required(login_url='/auth/logar/')
def excluir_paciente(request, id):
    paciente = get_object_or_404(Pacientes, id=id)

    # Segurança: Verifica se o paciente pertence ao nutri logado
    if not paciente.nutri == request.user:
        messages.error(request, 'Acesso negado.')
        return redirect(reverse('pacientes'))

    paciente.delete()
    messages.success(request, 'Paciente excluído com sucesso!')
    return redirect(reverse('pacientes'))    