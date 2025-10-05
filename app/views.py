from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from .models import Chat, Mensagem
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from app.services.chat_gpt import gerar_resposta, gerar_nome_chat
from django.http import StreamingHttpResponse, HttpResponse
from django.shortcuts import get_object_or_404

# Create your views here.

def index(request):
    # organiza os chats do usuario em ordem decrescente de id (mais recentes primeiro)
    if not request.user.is_authenticated:
        chats = []
    else:
        chats = Chat.listar_chats(request.user)
    return render(request, 'index.html', {'chats': chats})

# AUTENTICAÇÃO

def register(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        if User.objects.filter(username=username).exists():
            messages.error(request, 'Usuário já existe')
            return redirect('register')
        user = User.objects.create_user(username=username, password=password)
        login(request, user)
        return redirect('index')
    return render(request, 'register.html')


def login_view(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect('index')
        else:
            messages.error(request, 'Credenciais inválidas')
            return redirect('login')
    return render(request, 'login.html')


@login_required(login_url='login')
def logout_view(request):
    logout(request)
    return redirect('login')

# MANTER CHATS


@login_required(login_url='login')
def criar_chat(request):
    if request.method == 'POST':
        primeira_mensagem = request.POST['primeira_mensagem']
        temporada = request.POST['temporada']
        if primeira_mensagem:
            nome = gerar_nome_chat(primeira_mensagem)
            Chat.criar_chat(request.user, nome, primeira_mensagem, temporada)
            return redirect('chat', chat_id=Chat.objects.latest('id').id)
        messages.error(request, 'Mensagem vazia')
        return redirect('index')
    return redirect('index')


@login_required(login_url='login')
def editar_chat(request, chat_id):
    if request.method == 'POST':
        novo_nome = request.POST['novo_nome']
        chat = Chat.get_chat(chat_id, request.user)
        if chat and novo_nome:
            chat.editar_nome(novo_nome)
            # redireciona para mesma pagina que o usuario esta quando edita o nome do chat
            return redirect(request.META.get('HTTP_REFERER', 'index'))
        messages.error(request, 'Chat não encontrado ou nome vazio')
        return redirect('index')
    return redirect('index')


@login_required(login_url='login')
def excluir_chat(request, chat_id):
    chat = Chat.get_chat(chat_id, request.user)
    if chat:
        chat.excluir_chat()
        return redirect('index')
    messages.error(request, 'Chat não encontrado')
    return redirect('index')


# MANTER MENSAGENS

@login_required(login_url='login')
def adicionar_mensagem(request, chat_id):
    if request.method == 'POST':
        texto = request.POST['texto']
        temporada = request.POST['temporada']
        chat = Chat.get_chat(chat_id, request.user)
        if chat and texto:
            Mensagem.adicionar_mensagem(chat, texto, temporada)
            return redirect('chat', chat_id=chat.id)
        messages.error(request, 'Chat não encontrado ou mensagem vazia')
        return redirect('chat', chat_id=chat.id if chat else 'index')
    return redirect('index')


@login_required(login_url='login')
def editar_mensagem(request, mensagem_id):
    if request.method == 'POST':
        novo_texto = request.POST['novo_texto']
        mensagem = Mensagem.objects.get(id=mensagem_id)
        if mensagem and novo_texto:
            mensagem.editar_mensagem(novo_texto)
            return redirect('chat', chat_id=mensagem.chat.id)
        messages.error(request, 'Mensagem não encontrada ou texto vazio')
        return redirect('chat', chat_id=mensagem.chat.id if mensagem else 'index')
    return redirect('index')


@login_required(login_url='login')
def stream_resposta_chat(request, mensagem_id):
    mensagem = get_object_or_404(Mensagem, id=mensagem_id)
    chat = Chat.get_chat(mensagem.chat.id, request.user)
    # Se já existe resposta completa, retorna direto
    if mensagem.resposta:
        return HttpResponse(mensagem.resposta, content_type='text/plain')

    resposta_chunks = []

    def generate():
        try:
            for chunk in gerar_resposta(chat, temporada=mensagem.temporada):
                resposta_chunks.append(chunk)
                yield chunk
        finally:
            if resposta_chunks:
                mensagem.resposta = ''.join(resposta_chunks)
                mensagem.save()

    response = StreamingHttpResponse(generate())
    response['Cache-Control'] = 'no-cache'
    response['X-Accel-Buffering'] = 'no'
    return response

# VISUALIZAR CHAT E MENSAGENS


@login_required(login_url='login')
def chat(request, chat_id):
    chat_principal = Chat.get_chat(chat_id, request.user)
    chats = Chat.listar_chats(request.user)
    if chat_principal:
        mensagens = Mensagem.listar_mensagens(chat_principal)
        return render(request, 'chat.html', {'chat_principal': chat_principal, 'mensagens': mensagens, 'chats': chats})
    messages.error(request, 'Chat não encontrado')
    return redirect('index')
