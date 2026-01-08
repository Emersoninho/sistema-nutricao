# 🥗 Sistema de Gestão para Nutricionistas

Este projeto é uma aplicação web completa desenvolvida em **Django**, focada em ajudar profissionais da nutrição a gerir pacientes, acompanhar a evolução física e definir metas de saúde de forma organizada.

## 🚀 Funcionalidades Principal
- **Gestão de Pacientes:** Registo completo com foto e dados de contacto.
- **Acompanhamento de Medidas:** Registo de peso, altura, percentual de gordura e massa muscular.
- **Gráficos Dinâmicos:** Visualização da evolução do peso através de gráficos (Chart.js).
- **Cálculo de IMC:** Classificação automática do estado nutricional.
- **Progresso de Metas:** Barra de progresso visual que mostra quão perto o paciente está do seu peso ideal.
- **Segurança:** Acesso restrito apenas a nutricionistas autenticados.

## ✨ Funcionalidades

- **🔐 Autenticação e Segurança:**
    - Sistema de login seguro.
    - Recuperação de conta via e-mail com fluxo de redefinição de senha.
    - Verificação de login enviada por e-mail para maior segurança.

- **📲 Integração com WhatsApp:**
    - Geração de links dinâmicos para o **WhatsApp Web**.
    - Notificações automáticas avisando o paciente para verificar o e-mail e realizar o login.

- **📄 Geração de Relatórios (PDF):**
    - Exportação de planos alimentares profissionais.
    - Documentos gerados dinamicamente com suporte a assinaturas digitais (pyHanko).

- **📊 Gestão de Pacientes:**
    - Cadastro completo de dados e histórico.
    - Acompanhamento de evolução física.

## 🛠️ Tecnologias Utilizadas
- **Backend:** Python 3.x, Django 6.0
- **Frontend:** HTML5, CSS3, Bootstrap 4
- **Gráficos:** Chart.js
- **Banco de Dados:** SQLite (pode ser migrado para PostgreSQL)
- **Segurança:** Variáveis de ambiente com `python-dotenv`
- **Processamento de Imagem:** Pillow
- **Geração de PDF:** xhtml2pdf, ReportLab, pypdf
- **Criptografia/Documentos:** pyHanko, cryptography
- **Comunicação:** Integração via URL Dinâmica (WhatsApp) e Protocolo SMTP (E-mail)

## 📦 Como Instalar e Correr o Projeto

1. **Clonar o repositório:**
   ```bash
   git clone [https://github.com/Emersoninho/django_gestao_nutricionista.git](https://github.com/Emersoninho/django_gestao_nutricionista.git)