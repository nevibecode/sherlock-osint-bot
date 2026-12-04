"""
Sherlock OSINT Bot — Full OSINT Telegram Bot
Modules: Username (Maigret), Email (Holehe), Phone (phonenumbers + PhoneInfoga)
"""

import asyncio
import logging
import re
from html import escape

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, BotCommand
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ContextTypes,
    filters,
)
from telegram.constants import ParseMode, ChatAction

from config import BOT_TOKEN, MAX_SITES
from modules.username_scanner import scan_username, format_username_results
from modules.email_scanner import scan_email, format_email_results
from modules.phone_scanner import scan_phone, format_phone_results
from modules.name_scanner import scan_name, format_name_results

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

# ─────────────────── Helpers ───────────────────

EMAIL_RE = re.compile(r"^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$")
PHONE_RE = re.compile(r"^\+?\d{7,15}$")
USERNAME_RE = re.compile(r"^[a-zA-Z0-9._\-]{2,64}$")
NAME_RE = re.compile(r"^[a-zA-Zа-яА-ЯёЁӘәҒғҚқҢңӨөҮүΡΠ»Ρ»\s\-]{2,60}$")


def detect_input_type(text: str) -> str:
    """Auto-detect what the user sent."""
    text = text.strip()
    if EMAIL_RE.match(text):
        return "email"
    if PHONE_RE.match(text.replace(" ", "").replace("-", "")):
        return "phone"
    # If contains space and looks like a name (first + last)
    if " " in text and NAME_RE.match(text) and len(text.split()) >= 2:
        return "name"
    if USERNAME_RE.match(text):
        return "username"
    # Cyrillic text with space = likely a name
    if " " in text and re.search(r'[а-яёА-ЯЁ]', text):
        return "name"
    return "unknown"


# ─────────────────── Commands ───────────────────

async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Welcome message."""
    keyboard = [
        [
            InlineKeyboardButton("πŸ" Username", callback_data="help_username"),
            InlineKeyboardButton("πŸ"§ Email", callback_data="help_email"),
        ],
        [
            InlineKeyboardButton("πŸ"± Phone", callback_data="help_phone"),
            InlineKeyboardButton("πŸ"– Help", callback_data="help_full"),
        ],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await update.message.reply_text(
        f"πŸ•΅οΈ <b>Sherlock OSINT Bot</b>\n"
        f"\n"
        f"Полный OSINT-разведчик в Telegram.\n"
        f"\n"
        f"<b>Просто отправь мне:</b>\n"
        f"  β€' <code>username</code> β†' пробью по 500+ сайтам\n"
        f"  β€' <code>email@example.com</code> β†' чекну на 120+ платформах\n"
        f"  β€' <code>+77001234567</code> β†' инфо о номере\n"
        f"  β€' <code>Имя Фамилия</code> β†' OSINT по имени\n"
        f"\n"
        f"<b>Команды:</b>\n"
        f"/username &lt;nick&gt; β†' поиск юзернейма\n"
        f"/email &lt;addr&gt; β†' разведка email\n"
        f"/phone &lt;number&gt; β†' пробить номер\n"
        f"/name &lt;Имя Фамилия&gt; β†' поиск по имени\n"
        f"/help β†' справка\n",
        parse_mode=ParseMode.HTML,
        reply_markup=reply_markup,
    )


async def cmd_help(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Help command."""
    await update.message.reply_text(
        f"πŸ"– <b>Справка</b>\n"
        f"\n"
        f"<b>Автоматическое определение:</b>\n"
        f"Просто отправь текст — бот сам определит тип.\n"
        f"\n"
        f"<b>Модули:</b>\n"
        f"\n"
        f"πŸ" <b>Username OSINT</b> (Maigret)\n"
        f"Поиск аккаунтов по юзернейму на 500+ сайтах.\n"
        f"Пример: <code>/username darkhan</code>\n"
        f"\n"
        f"πŸ"§ <b>Email OSINT</b> (Holehe)\n"
        f"Проверяет на каких сервисах зарегистрирован email.\n"
        f"Пример: <code>/email test@gmail.com</code>\n"
        f"\n"
        f"πŸ"± <b>Phone OSINT</b> (PhoneInfoga)\n"
        f"Информация о номере: страна, оператор, тип линии.\n"
        f"Пример: <code>/phone +77001234567</code>\n"
        f"\n"
        f"πŸ'€ <b>Name OSINT</b>\n"
        f"Поиск по имени: соцсети, Google dorks, публичные базы, генерация username.\n"
        f"Пример: <code>/name Дархан Сериков</code>\n",
        parse_mode=ParseMode.HTML,
    )


async def cmd_username(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Scan a username."""
    if not context.args:
        await update.message.reply_text(
            "Использование: <code>/username nick</code>",
            parse_mode=ParseMode.HTML,
        )
        return

    username = context.args[0].strip().lstrip("@")
    await _do_username_scan(update, username)


async def cmd_email(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Scan an email."""
    if not context.args:
        await update.message.reply_text(
            "Использование: <code>/email user@example.com</code>",
            parse_mode=ParseMode.HTML,
        )
        return

    email = context.args[0].strip()
    await _do_email_scan(update, email)


async def cmd_phone(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Scan a phone number."""
    if not context.args:
        await update.message.reply_text(
            "Использование: <code>/phone +77001234567</code>",
            parse_mode=ParseMode.HTML,
        )
        return

    phone = "".join(context.args).strip()
    await _do_phone_scan(update, phone)


async def cmd_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Scan by full name."""
    if not context.args:
        await update.message.reply_text(
            "Использование: <code>/name Имя Фамилия</code>",
            parse_mode=ParseMode.HTML,
        )
        return

    full_name = " ".join(context.args).strip()
    await _do_name_scan(update, full_name)


# ─────────────────── Auto-detect handler ───────────────────

async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Auto-detect input type and scan."""
    text = update.message.text.strip()

    if text.startswith("/"):
        return

    input_type = detect_input_type(text)

    if input_type == "email":
        await _do_email_scan(update, text)
    elif input_type == "phone":
        await _do_phone_scan(update, text.replace(" ", "").replace("-", ""))
    elif input_type == "name":
        await _do_name_scan(update, text)
    elif input_type == "username":
        # Ask user to confirm
        keyboard = [
            [
                InlineKeyboardButton("πŸ" Как username", callback_data=f"scan_user_{text}"),
                InlineKeyboardButton("πŸ'€ Как имя", callback_data=f"scan_name_{text}"),
            ],
            [
                InlineKeyboardButton("πŸ"§ Как email", callback_data=f"scan_email_{text}"),
                InlineKeyboardButton("πŸ"± Как телефон", callback_data=f"scan_phone_{text}"),
            ],
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await update.message.reply_text(
            f"πŸ€" <code>{escape(text)}</code>\n\n"
            f"Похоже на username. Как сканировать?",
            parse_mode=ParseMode.HTML,
            reply_markup=reply_markup,
        )
    else:
        await update.message.reply_text(
            f"⚠️ Не распознал тип ввода.\n\n"
            f"Отправь:\n"
            f"  β€' username (латиница, 2-64 символа)\n"
            f"  β€' email@example.com\n"
            f"  β€' +77001234567\n"
            f"  β€' Имя Фамилия",
            parse_mode=ParseMode.HTML,
        )


# ─────────────────── Callback handler ───────────────────

async def handle_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle inline keyboard callbacks."""
    query = update.callback_query
    await query.answer()

    data = query.data

    if data.startswith("scan_user_"):
        username = data[len("scan_user_"):]
        await query.edit_message_text(f"πŸ" Сканирую username: <code>{escape(username)}</code>...", parse_mode=ParseMode.HTML)
        result = await scan_username(username, max_sites=MAX_SITES)
        text = format_username_results(result)
        await query.edit_message_text(text, parse_mode=ParseMode.HTML, disable_web_page_preview=True)

    elif data.startswith("scan_email_"):
        email = data[len("scan_email_"):]
        await query.edit_message_text(f"πŸ"§ Сканирую email: <code>{escape(email)}</code>...", parse_mode=ParseMode.HTML)
        result = await scan_email(email)
        text = format_email_results(result)
        await query.edit_message_text(text, parse_mode=ParseMode.HTML, disable_web_page_preview=True)

    elif data.startswith("scan_name_"):
        name = data[len("scan_name_"):]
        await query.edit_message_text(f"πŸ'€ Ищу ΠΈΠ½Ρ„ΠΎΡ€ΠΌΠ°Ρ†ΠΈΡŽ ΠΎ: <code>{escape(name)}</code>...", parse_mode=ParseMode.HTML)
        result = await scan_name(name)
        text = format_name_results(result)
        # Split long messages
        if len(text) > 4000:
            parts = _split_message(text)
            await query.edit_message_text(parts[0], parse_mode=ParseMode.HTML, disable_web_page_preview=True)
            for part in parts[1:]:
                await query.message.reply_text(part, parse_mode=ParseMode.HTML, disable_web_page_preview=True)
        else:
            await query.edit_message_text(text, parse_mode=ParseMode.HTML, disable_web_page_preview=True)

    elif data.startswith("scan_phone_"):
        phone = data[len("scan_phone_"):]
        await query.edit_message_text(f"πŸ"± Сканирую номер: <code>{escape(phone)}</code>...", parse_mode=ParseMode.HTML)
        result = await scan_phone(phone)
        text = format_phone_results(result)
        await query.edit_message_text(text, parse_mode=ParseMode.HTML, disable_web_page_preview=True)

    elif data == "help_username":
        await query.edit_message_text(
            "πŸ" <b>Username OSINT</b>\n\n"
            "Powered by <b>Maigret</b> — сканирует 500-3000+ сайтов.\n\n"
            "Использование:\n"
            "  β€' <code>/username darkhan</code>\n"
            "  β€' Или просто отправь username\n\n"
            "Находит аккаунты на: GitHub, Instagram, Twitter, Reddit, TikTok, LinkedIn, VK, Telegram и сотнях других.",
            parse_mode=ParseMode.HTML,
        )

    elif data == "help_email":
        await query.edit_message_text(
            "πŸ"§ <b>Email OSINT</b>\n\n"
            "Powered by <b>Holehe</b> — проверяет 120+ платформ.\n\n"
            "Использование:\n"
            "  β€' <code>/email target@gmail.com</code>\n"
            "  β€' Или просто отправь email\n\n"
            "Определяет на каких сервисах зарегистрирован email, иногда показывает recovery-данные.",
            parse_mode=ParseMode.HTML,
        )

    elif data == "help_phone":
        await query.edit_message_text(
            "πŸ"± <b>Phone OSINT</b>\n\n"
            "Powered by <b>phonenumbers</b> + <b>PhoneInfoga</b>.\n\n"
            "Использование:\n"
            "  β€' <code>/phone +77001234567</code>\n"
            "  β€' Или просто отправь номер\n\n"
            "Определяет: страну, оператора, тип линии, часовой пояс. Генерирует Google dorks.",
            parse_mode=ParseMode.HTML,
        )

    elif data == "help_full":
        await query.edit_message_text(
            "πŸ"– <b>Полная справка</b>\n\n"
            "Бот автоматически определяет тип ввода:\n"
            "  β€' Email β†' email OSINT\n"
            "  β€' Номер (+...) β†' phone OSINT\n"
            "  β€' Текст β†' username OSINT\n\n"
            "Команды: /username, /email, /phone, /help",
            parse_mode=ParseMode.HTML,
        )


def _split_message(text: str, limit: int = 4000) -> list[str]:
    """Split a long HTML message into parts that fit Telegram's limit."""
    if len(text) <= limit:
        return [text]
    parts = []
    lines = text.split("\n")
    current = []
    current_len = 0
    for line in lines:
        if current_len + len(line) + 1 > limit and current:
            parts.append("\n".join(current))
            current = [line]
            current_len = len(line)
        else:
            current.append(line)
            current_len += len(line) + 1
    if current:
        parts.append("\n".join(current))
    return parts


# ─────────────────── Scan wrappers ───────────────────

async def _do_username_scan(update: Update, username: str):
    """Execute username scan with typing indicator."""
    msg = await update.message.reply_text(
        f"πŸ" Сканирую <code>{escape(username)}</code> по {MAX_SITES}+ сайтам...\n"
        f"Это может занять 1-5 минут.",
        parse_mode=ParseMode.HTML,
    )

    await update.message.chat.send_action(ChatAction.TYPING)

    result = await scan_username(username, max_sites=MAX_SITES)
    text = format_username_results(result)

    try:
        await msg.edit_text(text, parse_mode=ParseMode.HTML, disable_web_page_preview=True)
    except Exception:
        await update.message.reply_text(text, parse_mode=ParseMode.HTML, disable_web_page_preview=True)


async def _do_email_scan(update: Update, email: str):
    """Execute email scan."""
    msg = await update.message.reply_text(
        f"πŸ"§ Сканирую <code>{escape(email)}</code> на 120+ платформах...",
        parse_mode=ParseMode.HTML,
    )

    await update.message.chat.send_action(ChatAction.TYPING)

    result = await scan_email(email)
    text = format_email_results(result)

    try:
        await msg.edit_text(text, parse_mode=ParseMode.HTML, disable_web_page_preview=True)
    except Exception:
        await update.message.reply_text(text, parse_mode=ParseMode.HTML, disable_web_page_preview=True)


async def _do_phone_scan(update: Update, phone: str):
    """Execute phone scan."""
    msg = await update.message.reply_text(
        f"πŸ"± Анализирую <code>{escape(phone)}</code>...",
        parse_mode=ParseMode.HTML,
    )

    await update.message.chat.send_action(ChatAction.TYPING)

    result = await scan_phone(phone)
    text = format_phone_results(result)

    try:
        await msg.edit_text(text, parse_mode=ParseMode.HTML, disable_web_page_preview=True)
    except Exception:
        await update.message.reply_text(text, parse_mode=ParseMode.HTML, disable_web_page_preview=True)


async def _do_name_scan(update: Update, full_name: str):
    """Execute name OSINT scan."""
    msg = await update.message.reply_text(
        f"πŸ'€ Π—Π°ΠΏΡƒΡΠΊΠ°ΡŽ ΠΏΠΎΠ»Π½Ρ‹ΠΉ OSINT ΠΏΠΎ: <code>{escape(full_name)}</code>...\n"
        f"Π"Π΅Π½Π΅Ρ€ΠΈΡ€ΡƒΡŽ ссылки для поиска Π²ΠΎ всСх источниках...",
        parse_mode=ParseMode.HTML,
    )

    await update.message.chat.send_action(ChatAction.TYPING)

    result = await scan_name(full_name)
    text = format_name_results(result)

    # Split into multiple messages if too long
    parts = _split_message(text)
    try:
        await msg.edit_text(parts[0], parse_mode=ParseMode.HTML, disable_web_page_preview=True)
        for part in parts[1:]:
            await asyncio.sleep(0.3)
            await update.message.reply_text(part, parse_mode=ParseMode.HTML, disable_web_page_preview=True)
    except Exception:
        for part in parts:
            await update.message.reply_text(part, parse_mode=ParseMode.HTML, disable_web_page_preview=True)


# ─────────────────── Error handler ───────────────────

async def error_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Log errors."""
    logger.error(f"Exception: {context.error}", exc_info=context.error)
    if update and update.message:
        await update.message.reply_text(
            "⚠️ Произошла ошибка. Попробуй ещё раз.",
            parse_mode=ParseMode.HTML,
        )


# ─────────────────── Main ───────────────────

def main():
    """Start the bot."""
    if not BOT_TOKEN:
        print("❌ TELEGRAM_BOT_TOKEN не задан!")
        print("Создай файл .env и добавь: TELEGRAM_BOT_TOKEN=your_token")
        return

    app = Application.builder().token(BOT_TOKEN).build()

    # Commands
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("help", cmd_help))
    app.add_handler(CommandHandler("username", cmd_username))
    app.add_handler(CommandHandler("email", cmd_email))
    app.add_handler(CommandHandler("phone", cmd_phone))
    app.add_handler(CommandHandler("name", cmd_name))

    # Callbacks
    app.add_handler(CallbackQueryHandler(handle_callback))

    # Auto-detect text messages
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))

    # Errors
    app.add_error_handler(error_handler)

    print("πŸ•΅οΈ Sherlock OSINT Bot запущен!")
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()
