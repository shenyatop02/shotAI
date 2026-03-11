# -*- coding: utf-8 -*-
"""
SHOT BOT - Telegram Bot Version
AI-помощник Шот с возможностью обучения
"""

import sys
import os
import asyncio
from datetime import datetime
from pathlib import Path

# Добавляем текущую папку в путь
current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)

# Проверяем наличие библиотек
try:
    from telegram import Update, ReplyKeyboardMarkup, ReplyKeyboardRemove
    from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
except ImportError:
    print("Ошибка: Не установлена библиотека python-telegram-bot")
    print("Установите: pip install python-telegram-bot")
    sys.exit(1)

# Импортируем ядро
try:
    from shot_brain import ShotBrain, BRAIN_PATH
except ImportError as e:
    print(f"Ошибка импорта shot_brain: {e}")
    sys.exit(1)

# ========== КОНФИГУРАЦИЯ ==========
BOT_TOKEN = "8700114336:AAGytJF_MyudAbZhWTRMpuUm3LnPRFe_ZxI"
ADMINS = ["JefariEpshtein", "I_SUhARiK"]  # Админы, которые могут обучать бота

# ========== ГЛОБАЛЬНЫЕ ПЕРЕМЕННЫЕ ==========
brain = ShotBrain()
user_modes = {}  # user_id -> "chat" или "learn"
last_queries = {}  # user_id -> последний запрос для поиска


# ========== КОМАНДЫ БОТА ==========

async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка команды /start"""
    user = update.effective_user
    username = user.username or "без имени"
    user_id = user.id
    
    if username.lower() in [a.lower() for a in ADMINS]:
        keyboard = [
            ["💬 Обычный чат", "🎓 Обучение Шота"],
            ["📊 Статистика", "❓ Помощь"]
        ]
        reply_markup = ReplyKeyboardMarkup(keyboard, resize_keyboard=True)
        
        await update.message.reply_text(
            f"🎯 Привет, админ @{username}!\n\n"
            f"Выбери режим работы:\n"
            f"• Обычный чат - общение с Шотом\n"
            f"• Обучение - учишь Шота новому\n"
            f"• Статистика - информация о мозге\n"
            f"• Помощь - список команд",
            reply_markup=reply_markup
        )
    else:
        await update.message.reply_text(
            f"👋 Привет, @{username}!\n\n"
            f"Я Шот - AI-помощник, специализируюсь на программировании.\n"
            f"Могу помочь с кодом, ответить на вопросы и просто поболтать.\n\n"
            f"Команды:\n"
            f"/start - начать диалог\n"
            f"/help - помощь\n"
            f"/stats - статистика\n"
            f"/reload - обновить знания"
        )
    
    user_modes[user_id] = "chat"


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка команды /help"""
    user = update.effective_user
    username = user.username or ""
    
    help_text = (
        "🤖 **Шот - AI-помощник**\n\n"
        "**Команды:**\n"
        "/start - Начать диалог\n"
        "/help - Эта справка\n"
        "/stats - Статистика мозга\n"
        "/reload - Обновить знания из brain.txt\n"
        "/mode - Сменить режим (для админа)\n\n"
        "**Поиск в интернете:**\n"
        "Напиши `найди вопрос` - и я поищу ответ\n\n"
    )
    
    if username.lower() in [a.lower() for a in ADMINS]:
        help_text += (
            "**Режимы (только для админов):**\n"
            "• Обычный чат - общение\n"
            "• Обучение - учишь меня новому\n\n"
            "В режиме обучения пиши:\n"
            "`вопрос -> ответ`\n"
            "Я запомню эту связь навсегда!"
        )
    
    await update.message.reply_text(help_text, parse_mode='Markdown')


async def stats_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка команды /stats"""
    stats = brain.get_stats()
    
    brain_mtime = "неизвестно"
    if BRAIN_PATH.exists():
        mtime = BRAIN_PATH.stat().st_mtime
        brain_mtime = datetime.fromtimestamp(mtime).strftime("%Y-%m-%d %H:%M:%S")
    
    stats_text = (
        f"📊 **Статистика мозга Шота**\n\n"
        f"💬 Разговоров: {stats['conversations']}\n"
        f"🔧 Паттернов кода: {stats['code_patterns']}\n"
        f"📚 Знаний: {stats['knowledge']}\n"
        f"✅ Изучено: {stats['learned']}\n"
        f"📖 Словарь: {stats['vocabulary']} слов\n\n"
        f"📁 Brain обновлён: {brain_mtime}"
    )
    
    await update.message.reply_text(stats_text, parse_mode='Markdown')


async def reload_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка команды /reload"""
    brain.reload_brain()
    await update.message.reply_text("✅ Мозг обновлён! Загрузил новые знания из brain.txt")


async def mode_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Смена режима (только для админа)"""
    user = update.effective_user
    username = user.username or ""
    user_id = user.id
    
    if username.lower() not in [a.lower() for a in ADMINS]:
        await update.message.reply_text("⛔ Эта команда только для админов!")
        return
    
    current_mode = user_modes.get(user_id, "chat")
    new_mode = "learn" if current_mode == "chat" else "chat"
    user_modes[user_id] = new_mode
    
    mode_text = "🎓 Обучение" if new_mode == "learn" else "💬 Обычный чат"
    await update.message.reply_text(f"✅ Режим изменён: {mode_text}")


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка текстовых сообщений"""
    user = update.effective_user
    username = user.username or ""
    user_id = user.id
    message_text = update.message.text
    
    # Обработка кнопок
    if message_text == "💬 Обычный чат":
        user_modes[user_id] = "chat"
        await update.message.reply_text("💬 Режим обычного чата активирован!", reply_markup=ReplyKeyboardRemove())
        return
    
    elif message_text == "🎓 Обучение Шота":
        user_modes[user_id] = "learn"
        await update.message.reply_text(
            "🎓 Режим обучения активирован!\n\n"
            "Формат обучения:\n"
            "`вопрос -> ответ`\n\n"
            "Пример:\n"
            "`что такое переменная -> Переменная - это контейнер для хранения данных`\n\n"
            "Я запомню и буду использовать в будущем!",
            parse_mode='Markdown'
        )
        return
    
    elif message_text == "📊 Статистика":
        await stats_command(update, context)
        return
    
    elif message_text == "❓ Помощь":
        await help_command(update, context)
        return
    
    elif message_text == "🔍 Найти в интернете":
        # Поиск последнего запроса
        query = last_queries.get(user_id, "")
        if not query:
            await update.message.reply_text("❓ Напиши сначала вопрос, а потом нажми кнопку поиска!")
            return
        
        await update.message.reply_text(f"🔍 Ищу: {query}...")
        result = brain.search_web(query)
        if result:
            await update.message.reply_text(f"🔍 **Результаты:**\n\n{result}", parse_mode='Markdown')
        else:
            await update.message.reply_text("❌ Не нашёл информацию. Попробуй сформулировать иначе.")
        return
    
    elif message_text == "💬 Просто болтать":
        await update.message.reply_text(
            "😊 Окей, давай просто поболтаем! Расскажи, как у тебя дела? Что нового?",
            reply_markup=ReplyKeyboardRemove()
        )
        return
    
    # Определяем режим
    mode = user_modes.get(user_id, "chat")
    
    # Режим обучения (только для админов)
    if mode == "learn" and username.lower() in [a.lower() for a in ADMINS]:
        if "->" in message_text:
            parts = message_text.split("->", 1)
            if len(parts) == 2:
                question = parts[0].strip()
                answer = parts[1].strip()
                
                brain.learn(question, answer)
                
                await update.message.reply_text(
                    f"✅ Запомнил!\n\n"
                    f"**Вопрос:** {question}\n"
                    f"**Ответ:** {answer}\n\n"
                    f"Теперь я буду отвечать так на этот вопрос.",
                    parse_mode='Markdown'
                )
                return
        else:
            response = brain.chat(message_text)
            await update.message.reply_text(
                f"{response}\n\n"
                f"💡 Хочешь научить меня другому ответу?\n"
                f"Напиши: `{message_text} -> твой ответ`",
                parse_mode='Markdown'
            )
            return
    
    # Обычный чат
    # Сохраняем запрос для возможного поиска
    last_queries[user_id] = message_text
    
    # Проверяем явный запрос на поиск
    if message_text.lower().startswith('найди ') or message_text.lower().startswith('поиск '):
        query = message_text.split(' ', 1)[1] if ' ' in message_text else message_text
        await update.message.reply_text(f"🔍 Ищу: {query}...")
        
        result = brain.search_web(query)
        if result:
            await update.message.reply_text(f"🔍 **Результаты:**\n\n{result}", parse_mode='Markdown')
        else:
            await update.message.reply_text("❌ Не нашёл. Попробуй иначе.")
        return
    
    # Получаем ответ
    response = brain.chat(message_text)
    
    # Если Шот не знает ответа - предлагаем поиск
    if "не знаю" in response.lower() or "не точный ответ" in response.lower():
        keyboard = [["🔍 Найти в интернете"], ["💬 Просто болтать"]]
        reply_markup = ReplyKeyboardMarkup(keyboard, resize_keyboard=True, one_time_keyboard=True)
        await update.message.reply_text(
            f"{response}\n\nНажми кнопку ниже 👇",
            reply_markup=reply_markup
        )
    else:
        await update.message.reply_text(response)


def main():
    """Главная функция"""
    print("\n" + "=" * 50)
    print("🤖 SHOT BOT v1.0")
    print("AI-помощник для Telegram")
    print("=" * 50)
    
    # Проверяем brain.txt
    if not BRAIN_PATH.exists():
        print("⚠️ Файл brain.txt не найден, создаю...")
        brain._create_default_brain()
    
    print("📊 Статистика мозга:")
    stats = brain.get_stats()
    print(f"   Разговоров: {stats['conversations']}")
    print(f"   Паттернов кода: {stats['code_patterns']}")
    print(f"   Знаний: {stats['knowledge']}")
    print(f"   Словарь: {stats['vocabulary']} слов")
    
    print("\n🚀 Запускаю бота...")
    print("-" * 50)
    
    # Создаём приложение
    application = Application.builder().token(BOT_TOKEN).build()
    
    # Добавляем обработчики
    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("stats", stats_command))
    application.add_handler(CommandHandler("reload", reload_command))
    application.add_handler(CommandHandler("mode", mode_command))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    
    # Запускаем
    print("✅ Бот запущен! Нажми Ctrl+C для остановки.\n")
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()