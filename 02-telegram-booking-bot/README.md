# Telegram Booking Bot for Small Businesses

A Telegram assistant for salons, clinics and studios. It answers common questions, takes appointments step by step and alerts the owner straight away.

## Features
- **FAQ auto-replies**: answers questions about opening hours, prices and address from free text
- **Guided booking** (`/book`): service → name → phone → date/time, with validation:
  - rejects invalid phone numbers
  - rejects times in the past
  - rejects times outside opening hours or on the closed day
- **Saves every booking** to `bookings.csv`, which opens directly in Excel
- **Owner notification**: each new booking is sent to the owner's Telegram
- `/cancel` stops a booking at any time

## Design
The conversation logic (`logic.py`) is kept separate from Telegram (`bot.py`). This makes it fully unit-tested and easy to move to WhatsApp, LINE or a website chat widget.

## Run it
```bash
pip install -r requirements.txt
cp .env.example .env      # add BOT_TOKEN from @BotFather and your OWNER_CHAT_ID
python bot.py
python -m pytest -q       # 3 tests: FAQ, full conversation incl. invalid inputs, CSV saving
```

## Easy extensions
- Google Sheets or a CRM instead of CSV
- Reminder message the day before
- Multiple staff calendars
- Payment links
