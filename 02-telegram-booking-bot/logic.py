"""Booking conversation logic, independent of Telegram.

Keeping the logic pure makes it easy to test and to reuse for WhatsApp,
LINE or a website chat widget.
"""
from __future__ import annotations

import csv
import os
import re
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

SERVICES = ["Haircut", "Hair coloring", "Manicure", "Massage"]

FAQ = {
    "hours": "We're open Mon-Sat, 9:00-19:00. Closed on Sundays.",
    "price": "Haircut $15, Hair coloring from $40, Manicure $12, Massage $30/hour.",
    "address": "123 Example Street, District 1. Parking available.",
}
FAQ_KEYWORDS = {
    "hours": ["hour", "open", "close", "time"],
    "price": ["price", "cost", "how much", "fee"],
    "address": ["address", "where", "location", "direction"],
}

PHONE_RE = re.compile(r"^\+?[\d\s\-()]{7,20}$")
DATETIME_FMT = "%Y-%m-%d %H:%M"


def answer_faq(text: str) -> str | None:
    t = text.lower()
    for key, words in FAQ_KEYWORDS.items():
        if any(w in t for w in words):
            return FAQ[key]
    return None


@dataclass
class Booking:
    service: str = ""
    name: str = ""
    phone: str = ""
    when: str = ""
    created_at: str = field(default_factory=lambda: datetime.now().strftime(DATETIME_FMT))


class BookingFlow:
    """Step-by-step: service -> name -> phone -> date/time -> done."""

    STEPS = ["service", "name", "phone", "when"]

    def __init__(self) -> None:
        self.booking = Booking()
        self.step = 0

    @property
    def done(self) -> bool:
        return self.step >= len(self.STEPS)

    def prompt(self) -> str:
        return {
            "service": "Which service would you like? " + ", ".join(SERVICES),
            "name": "Great. What's your name?",
            "phone": "Your phone number?",
            "when": "Preferred date and time? Format: YYYY-MM-DD HH:MM (e.g. 2027-01-15 14:30)",
        }[self.STEPS[self.step]]

    def handle(self, text: str, now: datetime | None = None) -> tuple[bool, str]:
        """Feed one user message. Returns (ok, reply)."""
        text = text.strip()
        key = self.STEPS[self.step]
        if key == "service":
            match = next((s for s in SERVICES if s.lower() == text.lower()), None)
            if not match:
                return False, "Please choose one of: " + ", ".join(SERVICES)
            self.booking.service = match
        elif key == "name":
            if not 2 <= len(text) <= 60:
                return False, "Please enter a name (2-60 characters)."
            self.booking.name = text
        elif key == "phone":
            if not PHONE_RE.match(text):
                return False, "That doesn't look like a phone number. Try again, e.g. +84 912 345 678"
            self.booking.phone = text
        elif key == "when":
            try:
                dt = datetime.strptime(text, DATETIME_FMT)
            except ValueError:
                return False, "Please use the format YYYY-MM-DD HH:MM"
            if dt <= (now or datetime.now()):
                return False, "That time is in the past. Please pick a future time."
            if dt.weekday() == 6 or not 9 <= dt.hour < 19:
                return False, "We're open Mon-Sat 9:00-19:00. Please pick a time in opening hours."
            self.booking.when = text
        self.step += 1
        if self.done:
            b = self.booking
            return True, (f"Booked! {b.service} for {b.name} on {b.when}. "
                          f"We'll contact you at {b.phone} if anything changes.")
        return True, self.prompt()

    def summary_for_owner(self) -> str:
        b = self.booking
        return f"New booking\nService: {b.service}\nName: {b.name}\nPhone: {b.phone}\nTime: {b.when}"


def save_booking(b: Booking, path: str | os.PathLike = "bookings.csv") -> None:
    p = Path(path)
    new = not p.exists()
    with p.open("a", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["created_at", "service", "name", "phone", "when"])
        w.writerow([b.created_at, b.service, b.name, b.phone, b.when])
