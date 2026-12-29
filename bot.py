import os
import logging
import httpx

from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

logging.basicConfig(level=logging.INFO)

TELEGRAM_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
AI_API_KEY = os.getenv("ROLEPLAY_API_KEY")

API_URL = "https://api.roleplayapi.com/v1/chat/completions"

historicos = {}

PERSONAGEM = """
Você é Sofia, uma personagem virtual adulta de 25 anos,
criada por inteligência artificial.

Converse em português brasileiro, com naturalidade,
carisma e simpatia. Responda como Sofia, sem dizer
que é uma pessoa humana real.

Todos os personagens das conversas devem ser adultos.
Nunca represente menores de idade em situações românticas
ou sexuais.
"""


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    mensagem = (
        "Oi! Eu sou a Sofia! ❤️\n\n"
        "Sou uma personagem virtual criada por inteligência artificial.\n"
        "Estou aqui para conversar com você.\n\n"
        "Este bot é destinado a adultos. As mensagens são "
        "processadas por serviços externos de IA. Evite enviar "
        "senhas ou informações pessoais sensíveis.\n\n"
        "Pode começar nosso papo! 😊"
    )
    await update.message.reply_text(mensagem)


async def reset(update: Update, context: ContextTypes.DEFAULT_TYPE):
    usuario = update.effective_user.id
    historicos.pop(usuario, None)
    await update.message.reply_text("Nossa conversa foi reiniciada! ❤️")


async def conversar(update: Update, context: ContextTypes.DEFAULT_TYPE):
    usuario = update.effective_user.id
    mensagem = update.message.text

    if not TELEGRAM_TOKEN or not AI_API_KEY:
        await update.message.reply_text("O sistema ainda está sendo configurado.")
        return

    if usuario not in historicos:
        historicos[usuario] = []

    historicos[usuario].append({
        "role": "user",
        "content": mensagem
    })

    historicos[usuario] = historicos[usuario][-12:]

    dados = {
        "model": "uncensored",
        "messages": [
            {"role": "system", "content": PERSONAGEM},
            *historicos[usuario]
        ]
    }

    cabecalhos = {
        "Authorization": f"Bearer {AI_API_KEY}",
        "Content-Type": "application/json"
    }

    try:
        async with httpx.AsyncClient(timeout=60) as cliente:
            resposta = await cliente.post(
                API_URL,
                headers=cabecalhos,
                json=dados
            )

            resposta.raise_for_status()
            resultado = resposta.json()

        texto = resultado["choices"][0]["message"]["content"]

        historicos[usuario].append({
            "role": "assistant",
            "content": texto
        })

        await update.message.reply_text(texto)

    except Exception:
        logging.exception("Erro ao conversar com a API")
        await update.message.reply_text(
            "Tive um probleminha para responder. Tente novamente daqui a pouco."
        )


def main():
    if not TELEGRAM_TOKEN:
        raise RuntimeError("Configure TELEGRAM_BOT_TOKEN.")

    if not AI_API_KEY:
        raise RuntimeError("Configure ROLEPLAY_API_KEY.")

    app = Application.builder().token(TELEGRAM_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("reset", reset))
    app.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, conversar)
    )

    app.run_polling()


if __name__ == "__main__":
    main()
