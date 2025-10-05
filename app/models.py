from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone

# Create your models here.

class Chat(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    nome = models.CharField(max_length=100)

    @classmethod
    def criar_chat(cls, user, nome, mensagem, temporada):
        chat = cls(user=user, nome=nome)
        chat.save()
        Mensagem.adicionar_mensagem(chat, mensagem, temporada)
        return chat
    
    @classmethod
    def listar_chats(cls, user):
        return cls.objects.filter(user=user).order_by('-id')
    
    @classmethod
    def get_chat(cls, chat_id, user):
        try:
            return cls.objects.get(id=chat_id, user=user)
        except cls.DoesNotExist:
            return None
    
    def excluir_chat(self):
        self.delete()
    
    def editar_nome(self, novo_nome):
        self.nome = novo_nome
        self.save()

    def __str__(self):
        return self.nome

class Mensagem(models.Model):
    chat = models.ForeignKey(Chat, on_delete=models.CASCADE)
    texto = models.TextField()
    resposta = models.TextField(blank=True, null=True)
    timestamp = models.DateTimeField(auto_now=True)
    temporada = models.CharField(max_length=50, default='default')

    @classmethod
    def adicionar_mensagem(cls, chat, texto, temporada):
        mensagem = cls(chat=chat, texto=texto, resposta=None, timestamp=models.DateTimeField(auto_now_add=True), temporada=temporada)
        mensagem.save()
        return mensagem
    
    @classmethod
    def listar_mensagens(cls, chat):
        return cls.objects.filter(chat=chat).order_by('timestamp')
    
    @classmethod
    def listar_respostas(cls, chat):
        return cls.objects.filter(chat=chat).order_by('timestamp')
    
    def editar_mensagem(self, novo_texto):
        #edita a mensagem, reseta a resposta e apaga todas as mensagens seguintes
        timestamp = self.timestamp
        Mensagem.objects.filter(chat=self.chat, timestamp__gt=timestamp).delete()
        self.texto = novo_texto
        self.resposta = None  # Limpa a resposta para regenerar
        self.save()

    @classmethod
    def listar_mensagem_resposta(cls, chat):
        lista_mensagem_resposta = []
        mensagens = Mensagem.listar_mensagens(chat)
        for mensagem in mensagens:
            lista_mensagem_resposta.append(
                {"role": "user", "content": mensagem.texto}
            )
            lista_mensagem_resposta.append(
                {"role": "assistant", "content": mensagem.resposta}
            )
        return lista_mensagem_resposta


