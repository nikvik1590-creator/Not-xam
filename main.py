import os
import logging
import httpx
from dotenv import load_dotenv
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

# Включаем логирование, чтобы видеть всё в панели Railway
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

load_dotenv()

# Вытаскиваем токены из переменных хостинга
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
OPENROUTER_TOKEN = os.getenv("OPENROUTER_TOKEN")

# Проверка токенов при запуске (выведется в консоль Railway)
print(f" СТАТУС ТГ-ТОКЕНА: {'ОК, пойман' if TELEGRAM_TOKEN else 'НЕ НАЙДЕН (NULL)'}")
print(f" СТАТУС ОР-ТОКЕНА: {'ОК, пойман' if OPENROUTER_TOKEN else 'НЕ НАЙДЕН (NULL)'}")

async def ask_openrouter(messages):
    url = "https://openrouter.ai/api/v1/chat/completions"
    
    # Тот самый заголовок, где ломалась авторизация. Теперь тут всё чётко.
    headers = {
        "Authorization": f"Bearer {OPENROUTER_TOKEN}",
        "Content-Type": "application/json"
    }
    
    data = {
        "model": "google/gemini-2.5-flash:free",
        "messages": messages
    }
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.post(url, headers=headers, json=data)
        response.raise_for_status()  # Если тут будет не 200 OK, код выдаст ошибку
        result = response.json()
        return result['choices'][0]['message']['content']

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Здорово! Я твой ИИ-помощник, готов к работе. Задавай свой вопрос!")

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_text = update.message.text
    
    # Показываем в консоли Railway, что бот взял сообщение в работу
    logger.info(f"Получено сообщение от пользователя: {user_text}")
    
    # Отправляем имитацию набора текста, чтобы юзер видел, что бот думает
    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action="typing")
    
    # Формируем историю для OpenRouter
    messages = [
        {"role": "user", "content": user_text}
    ]
    
    try:
        # Стучимся к нейросети
        answer = await ask_openrouter(messages)
        # Отвечаем пользователю в Телеграм
        await update.message.reply_text(answer)
    except httpx.HTTPStatusError as e:
        logger.error(f"Ошибка API OpenRouter: {e.response.status_code} - {e.response.text}")
        await update.message.reply_text(f"Ошибка нейросети (Код {e.response.status_code}). Проверь токен OpenRouter в Railway!")
    except Exception as e:
        logger.error(f"Неизвестная ошибка: {e}")
        await update.message.reply_text("Произошла какая-то дичь, повтори запрос позже.")

def main():
    if not TELEGRAM_TOKEN:
        logger.error("Критическая ошибка: TELEGRAM_TOKEN не задан!")
        return

    # Запуск бота
    application = Application.builder().token(TELEGRAM_TOKEN).build()
    
    application.add_handler(CommandHandler("start", start))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    
    logger.info("Бот успешно запущен и слушает серверы Telegram...")
    application.run_polling()

if __name__ == '__main__':
    main()

