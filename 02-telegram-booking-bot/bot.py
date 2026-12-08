"""Telegram booking bot for a small business (salon / clinic / studio).

Features:
  * /start menu, FAQ answers (hours, prices, address) from free text
  * /book guided booking: service -> name -> phone -> date/time with validation
  * Saves every booking to bookings.csv (opens in Excel)
  * Instantly notifies the owner's Telegram chat

Setup:
  1. Create a bot with @BotFather and copy the token.
  2. Copy .env.example to .env and fill BOT_TOKEN and OWNER_CHAT_ID.
  3. pip install -r requirements.txt && python bot.py
"""
from __future__ import annotations

import logging
import os
from pathlib import Path

from telegram import ReplyKeyboardMarkup, ReplyKeyboardRemove, Update
from telegram.ext import (Application, CommandHandler, ContextTypes,
                          MessageHandler, filters)

from logic import SERVICES, BookingFlow, answer_faq, save_booking

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("booking-bot")


def load_env(path: str = ".env") -> None:
    """Tiny .env loader so the project has no extra dependency."""
    p = Path(path)
    if not p.exists():
        return
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())


WELCOME = ("Hi! I'm the booking assistant.\n"
           "/book - make an appointment\n"
           "/cancel - stop the current booking\n"
           "Or just ask: opening hours, prices, address.")


async def start(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(WELCOME)


async def book(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    flow = BookingFlow()
    ctx.user_data["flow"] = flow
    kb = ReplyKeyboardMarkup([[s] for s in SERVICES], one_time_keyboard=True, resize_keyboard=True)
    await update.message.reply_text(flow.prompt(), reply_markup=kb)


async def cancel(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    ctx.user_data.pop("flow", None)
    await update.message.reply_text("Booking cancelled.", reply_markup=ReplyKeyboardRemove())


async def on_text(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    text = update.message.text or ""
    flow: BookingFlow | None = ctx.user_data.get("flow")
    if flow is None:
        reply = answer_faq(text) or "I can help with bookings (/book) or questions about hours, prices and address."
        await update.message.reply_text(reply)
        return
    ok, reply = flow.handle(text)
    await update.message.reply_text(reply, reply_markup=ReplyKeyboardRemove() if flow.done or flow.step > 0 else None)
    if flow.done:
        save_booking(flow.booking)
        owner = os.environ.get("OWNER_CHAT_ID")
        if owner:
            await ctx.bot.send_message(chat_id=int(owner), text=flow.summary_for_owner())
        ctx.user_data.pop("flow", None)
        log.info("booking saved: %s", flow.booking)


def main() -> None:
    load_env()
    token = os.environ.get("BOT_TOKEN")
    if not token:
        raise SystemExit("BOT_TOKEN is missing. Copy .env.example to .env and fill it in.")
    app = Application.builder().token(token).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("book", book))
    app.add_handler(CommandHandler("cancel", cancel))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_text))
    log.info("bot running")
    app.run_polling()


if __name__ == "__main__":
    main()
