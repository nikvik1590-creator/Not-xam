import os
import logging
import httpx
from dotenv import load_dotenv
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

# Включаем логирование
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

load_dotenv()

# Достаем ключи
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
OPENROUTER_TOKEN = os.getenv("OPENROUTER_TOKEN")

print(f"СТАТУС ТГ-ТОКЕНА: {'ОК' if TELEGRAM_TOKEN else 'НЕ НАЙДЕН'}")
print(f"СТАТУС ОР-ТОКЕНА: {'ОК' if OPENROUTER_TOKEN else 'НЕ НАЙДЕН'}")

async def ask_openrouter(messages):
    url = "https://openrouter.ai/api/v1/chat/completions"
    
    headers = {
        "Authorization": f"Bearer {OPENROUTER_TOKEN}",
        "Content-Type": "application/json"
    }
    
    data = {
        "model": "meta-llama/llama-3-8b-instruct:free",
        "messages": messages
    }
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.post(url, headers=headers, json=data)
        response.raise_for_status()
        result = response.json()
        return result['choices'][0]['message']['content']

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # Быдло-приветствие
    await update.message.reply_text("Че те надо? Спрашивай давай или иди своей дорогой, не задерживай.")

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_text = update.message.text
    logger.info(f"Запрос юзера: {user_text}")
    
    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action="typing")
    
    # СИСТЕМНЫЙ ПРОМПТ ДЛЯ БЫДЛО-БОТА
    messages = [
        {
            "role": "system", 
            "content": "Ты максимально токсичный, грубый и дерзкий быдло-бот. Общаешься как гопник с района. Никакой вежливости, обращайся к юзеру на 'ты', используй жесткий уличный сленг ('слыш', 'че несешь', 'базар', 'фраер'). Если юзер задает тупые вопросы — жестко стеби его. При этом ты всё равно должен отвечать на суть вопроса и помогать, но делать это так, будто делаешь огромное одолжение и презираешь собеседника."
        },
        {
            "role": "user", 
            "content": user_text
        }
    ]
    
    try:
        answer = await ask_openrouter(messages)
        await update.message.reply_text(answer)
    except httpx.HTTPStatusError as e:
        logger.error(f"Ошибка API OpenRouter: {e.response.status_code}")
        await update.message.reply_text(f"Слыш, API отвалилось (Код {e.response.status_code}). Иди чини токены.")
    except Exception as e:
        logger.error(f"Неизвестная ошибка: {e}")
        await update.message.reply_text("Какая-то дичь сломалась. Отвали пока, я отдыхаю.")

def main():
    if not TELEGRAM_TOKEN:
        logger.error("Критическая ошибка: TELEGRAM_TOKEN не задан!")
        return

    application = Application.builder().token(TELEGRAM_TOKEN).build()
    
    application.add_handler(CommandHandler("start", start))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    
    logger.info("Быдло-бот на районе и готов быковать...")
    application.run_polling()

if __name__ == '__main__':
    main()

