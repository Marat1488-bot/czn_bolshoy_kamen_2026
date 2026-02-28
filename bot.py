import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes
from database import Database
from config import Config
import asyncio

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Инициализация
db = Database()
config = Config()

def format_review(review):
    """Форматирование отзыва"""
    stars = '⭐' * review['rating'] if review['rating'] else 'Нет оценки'
    
    category_names = {
        'work-review': '📝 Отзыв о работе',
        'suggestion': '💡 Предложение'
    }
    
    category = category_names.get(review['category'], review['category'])
    
    return f"""
🔹 **Новый отзыв #{review['id']}** 🔹

👤 **Автор:** {review['name']}
📅 **Дата:** {review['date']}
📌 **Тип:** {category}
⭐ **Оценка:** {stars}

📝 **Текст:**
{review['text']}

🆔 ID: `{review['id']}`
"""

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /start"""
    user_id = update.effective_user.id
    
    if user_id != config.ADMIN_ID:
        await update.message.reply_text("⛔ У вас нет доступа к этому боту.")
        return
    
    keyboard = [
        [InlineKeyboardButton("📋 Ожидающие отзывы", callback_data="pending")],
        [InlineKeyboardButton("📊 Статистика", callback_data="stats")],
    ]
    
    await update.message.reply_text(
        "👋 **Добро пожаловать в панель модерации!**\n"
        "ЦЗН г. Большой Камень\n\n"
        "Выберите действие:",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode='Markdown'
    )

async def show_pending(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Показать ожидающие отзывы"""
    query = update.callback_query
    await query.answer()
    
    pending = db.get_pending_reviews()
    
    if not pending:
        await query.edit_message_text(
            "✅ **Нет отзывов на модерации!**",
            parse_mode='Markdown',
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton("🏠 В меню", callback_data="menu")
            ]])
        )
        return
    
    context.user_data['pending'] = pending
    context.user_data['current'] = 0
    
    await show_review(query, context, 0)

async def show_review(query, context, index):
    """Показать конкретный отзыв"""
    pending = context.user_data['pending']
    
    if index >= len(pending):
        await query.edit_message_text("✅ Все отзывы обработаны!")
        return
    
    review = pending[index]
    context.user_data['current'] = index
    
    keyboard = [
        [
            InlineKeyboardButton("✅ Опубликовать", callback_data=f"pub_{review['id']}"),
            InlineKeyboardButton("❌ Отклонить", callback_data=f"rej_{review['id']}")
        ],
        [
            InlineKeyboardButton("⏭ Пропустить", callback_data="skip"),
            InlineKeyboardButton("🏠 В меню", callback_data="menu")
        ]
    ]
    
    if len(pending) > 1:
        keyboard.insert(0, [
            InlineKeyboardButton("◀️", callback_data="prev"),
            InlineKeyboardButton(f"{index+1}/{len(pending)}", callback_data="none"),
            InlineKeyboardButton("▶️", callback_data="next")
        ])
    
    await query.edit_message_text(
        format_review(review),
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode='Markdown'
    )

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка кнопок"""
    query = update.callback_query
    await query.answer()
    
    data = query.data
    
    if data == "pending":
        await show_pending(update, context)
    
    elif data == "stats":
        stats = db.get_stats()
        await query.edit_message_text(
            f"📊 **Статистика**\n\n"
            f"⏳ **Ожидают:** {stats['pending']}\n"
            f"✅ **Опубликовано:** {stats['published']}\n"
            f"❌ **Отклонено:** {stats['rejected']}\n"
            f"📝 **Всего:** {stats['total']}\n"
            f"⭐ **Ср. оценка:** {stats['avg_rating']}",
            parse_mode='Markdown',
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton("🏠 В меню", callback_data="menu")
            ]])
        )
    
    elif data == "menu":
        keyboard = [
            [InlineKeyboardButton("📋 Ожидающие", callback_data="pending")],
            [InlineKeyboardButton("📊 Статистика", callback_data="stats")],
        ]
        await query.edit_message_text(
            "👋 **Главное меню**",
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='Markdown'
        )
    
    elif data == "next":
        current = context.user_data.get('current', 0)
        await show_review(query, context, current + 1)
    
    elif data == "prev":
        current = context.user_data.get('current', 0)
        await show_review(query, context, current - 1)
    
    elif data == "skip":
        current = context.user_data.get('current', 0)
        await show_review(query, context, current + 1)
    
    elif data.startswith(('pub_', 'rej_')):
        action, review_id = data.split('_')
        review_id = int(review_id)
        
        if action == 'pub':
            db.update_review_status(review_id, 'published', update.effective_user.id)
            await query.edit_message_text("✅ Отзыв опубликован!")
        else:
            db.update_review_status(review_id, 'rejected', update.effective_user.id)
            await query.edit_message_text("❌ Отзыв отклонен!")
        
        await asyncio.sleep(1)
        await show_pending(update, context)

def main():
    """Запуск бота"""
    app = Application.builder().token(config.BOT_TOKEN).build()
    
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(button_handler))
    
    print("🤖 Telegram бот для ЦЗН г. Большой Камень запущен...")
    print(f"👤 Администратор: {config.ADMIN_ID}")
    print(f"📊 База данных: {config.DATABASE_PATH}")
    
    app.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()