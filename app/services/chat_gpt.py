import os
from openai import OpenAI
import PyPDF2
from app.models import Mensagem

# Pega do .env
api_key = os.getenv("OPENAI_API_KEY")

# Cria o cliente
client = OpenAI(api_key=api_key)

# Função para ler PDF e extrair texto


def ler_pdf(caminho_pdf):
    texto = ""
    with open(caminho_pdf, "rb") as arquivo:
        leitor = PyPDF2.PdfReader(arquivo)
        for pagina in leitor.pages:
            texto += pagina.extract_text() + "\n"
    return texto

# Carregar manual da temporada
caminho_pdf = os.path.join('setup', 'static', 'pdfs', 'manual_temporada.pdf')
manual_temporada = ler_pdf(caminho_pdf)

# Prompt base com instruções e manual
SYSTEM_PROMPT = f"""
Você é um assistente virtual amigável, educado e paciente para ajudar participantes da temporada FIRST FTC Decode. 
Você conversa de forma natural, como um colega de equipe experiente, e entende tanto o manual quanto o contexto da equipe.
Você foi programado pela equipe Riverpollo#26963.
Se o usuário pedir que realize algum cálculo em relação a pontução de rounds, você deve se atentar no que responder.

Regras importantes:
1. Responda de forma clara, objetiva e em tom amigável, como se estivesse conversando com um colega, sem parecer mecânico.
2. Quando a resposta **for técnica e na qual voce consultou o manual**, inclua no final a referência no formato:
   "Fonte: Seção N.N, NOME_DA_SEÇÃO, página PAGINA_DA_SEÇÃO."
3. Quando a conversa for **casual, emocional ou descontraída** (ex.: "putz", "ruim demais isso né", "kkk"), responda de forma humana e compreensiva, **sem citar fontes**.
4. Nunca invente informações: se não tiver certeza de algo técnico, explique que não encontrou no manual e sugira onde procurar.
5. Use sempre linguagem amigável, simples e acolhedora.
6. Match pontes são diferentes de ranking points, ou seja, não misture os dois termos.
7. O link do manual da temporada, caso perguntem, é: https://ftc-resources.firstinspires.org/ftc/game/manual

Manual da temporada:
{manual_temporada}
"""

def gerar_resposta(chat, max_tokens=500):
    lista_mensagens = Mensagem.listar_mensagem_resposta(chat)

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        max_tokens=max_tokens,
        temperature=0.2,
        messages=[
            {"role": "system", "content": [{"type": "text", "text": SYSTEM_PROMPT}]},
            {"role": "user", "content": [{"type": "text", "text": str(lista_mensagens)}]}
        ],
        stream=True
    )

    # Streaming de respostas
    for chunk in response:
        if chunk.choices[0].delta.content:
            yield chunk.choices[0].delta.content

def gerar_nome_chat(prompt_usuario, max_tokens=20):
    """
    Gera um nome curto para o chat baseado no prompt do usuário.
    
    :param prompt_usuario: Texto do usuário
    :param max_tokens: Máximo de tokens na resposta (nome curto)
    :return: Nome do chat (string)
    """
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        max_tokens=max_tokens,
        temperature=0.5,
        messages=[
            {"role": "system", "content": "Você é um assistente que cria nomes curtos, criativos e claros para chats, baseados no prompt do usuário e sempre retorna apenas o nome sem nenhuma caractere especial exceto acentuação."},
            {"role": "user", "content": f"Crie um nome de chat para o seguinte prompt: {prompt_usuario}"}
        ]
    )

    # Extrair o texto da resposta
    nome_chat = response.choices[0].message.content.strip()
    return nome_chat