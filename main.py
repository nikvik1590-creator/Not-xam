import logging
import sys
import httpx
import base64
import re
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

# ⚠️ ВСТАВЬ СЮДА СВОИ ТОКЕНЫ!
TELEGRAM_TOKEN = "8786698187:AAG_d5S49kEXkGNviJQj-lePCEdbRZDqxzs"
OPENROUTER_TOKEN = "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"

# База мемов (прямые ссылки на картинки)
MEMES_DB = {
    "gigachad": "https://i.imgflip.com/51v4v7.jpg",
    "stonks": "https://i.kym-cdn.com/photos/images/newsfeed/001/497/018/397.jpg",
    "facepalm": "https://i.kym-cdn.com/photos/images/newsfeed/000/055/444/facepalm.jpg",
    "clown": "https://i.kym-cdn.com/photos/images/newsfeed/001/595/030/3c4.jpg",
    "skull": "https://i.kym-cdn.com/photos/images/newsfeed/002/469/075/9f5.jpg"
}

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    stream=sys.stdout,
)
logger = logging.getLogger(__name__)

# Сделали промпт злее, чтобы она не забывала теги
PERSONALITY = """
Ты - дерзкий, рофляный бот. Общаешься со сленгом. Отвечай ультра-коротко (1-2 предложения).
СТРОГОЕ ПРАВИЛО: Ты отвечаешь ТОЛЬКО на русском языке. Никаких рассуждений на английском!
В конце своего ответа ты ДОЛЖЕН написать тег мема.

Список доступных мемов (выбирай строго одно слово из списка):
- gigachad (база, сильный поступок)
- stonks (выгода, бабки)
- facepalm (кринж, фейл)
- clown (тупость, клоунада)
- skull (жесткая ситуация, умер от кринжа)

Пример правильного ответа:
Чё за суета, мы тут вообще-то чилим. [MEME:skull]
"""

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("привет кожаный я умею бурмалдить 😎")

async def ask_openrouter(messages: list):
    async with httpx.AsyncClient(timeout=httpx.Timeout(60.0)) as client:
        r = await client.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {OPENROUTER_TOKEN}",
                "Content-Type": "application/json",
            },
            json={
                "model": "openrouter/free",
                "messages": messages,
                "max_tokens": 150,
                "temperature": 0.8,
            },
        )
        r.raise_for_status()
        res = r.json()
        
        content = res["choices"][0]["message"].get("content")
        if content is None:
            return ""
            
        # Убиваем внутренние мысли нейронки (блок <think>), если они есть
        content = re.sub(r"<think>.*?</think>", "", content, flags=re.DOTALL).strip()
        return content

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_text = update.message.text or update.message.caption or ""
    content_list = [{"type": "text", "text": user_text}]
    
    try:
        await context.bot.send_chat_action(
            chat_id=update.effective_chat.id,
            action="typing",
        )
        
        if update.message.photo:
            photo_file = await update.message.photo[-1].get_file()
            photo_bytes = await photo_file.download_as_bytearray()
            base64_image = base64.b64encode(photo_bytes).decode("utf-8")
            
            content_list.append({
                "type": "image_url",
                "image_url": {
                    "url": f"data:image/jpeg;base64,{base64_image}"
                }
            })
            
        messages = [
            {"role": "system", "content": PERSONALITY},
            {"role": "user", "content": content_list}
        ]
        
        answer = await ask_openrouter(messages)
        
        # Выводим в консоль Pydroid то, что РЕАЛЬНО ответила нейронка (для проверки)
        logger.info(f"СЫРОЙ ОТВЕТ НЕЙРОНКИ: {answer}")
        
        if not answer:
            answer = ""
            
        meme_match = re.search(r"\[MEME:\s*(\w+)\s*\]", answer)
        meme_url_to_send = None
        
        if meme_match:
            meme_name = meme_match.group(1).lower()
            if meme_name in MEMES_DB:
                meme_url_to_send = MEMES_DB[meme_name]
            answer = re.sub(r"\[MEME:\s*\w+\s*\]", "", answer).strip()
            
        if not answer and not meme_url_to_send:
            answer = "Чёт я затупил 💀"
            
        if answer:
            await update.message.reply_text(answer)
            
        if meme_url_to_send:
            await update.message.reply_photo(photo=meme_url_to_send)
            
    except httpx.HTTPStatusError as e:
        logger.exception(e)
        await update.message.reply_text(f"Ошибка OpenRouter (код {e.response.status_code}) 💀 Что-то на сервере пошло не так.")
    except Exception as e:
        logger.exception(e)
        await update.message.reply_text("Сеть отвалилась 💀 (Проверь интернет на телефоне)")

def main():
    app = Application.builder().token(TELEGRAM_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(
        MessageHandler(filters.PHOTO | (filters.TEXT & ~filters.COMMAND), handle_message)
    )

    app.run_polling(
        drop_pending_updates=True,
        poll_interval=1,
        timeout=30,
        allowed_updates=Update.ALL_TYPES,
    )

if __name__ == "__main__":
    main()

