import csv
from datetime import datetime

from logic import BookingFlow, answer_faq, save_booking

NOW = datetime(2027, 1, 10, 10, 0)  # a Sunday morning


def test_faq():
    assert "Mon-Sat" in answer_faq("What time do you open?")
    assert "$15" in answer_faq("how much is a haircut")
    assert "Street" in answer_faq("where are you?")
    assert answer_faq("hello") is None


def test_full_booking_conversation():
    f = BookingFlow()
    assert "service" in f.prompt().lower()
    assert f.handle("pizza", NOW)[0] is False          # invalid service
    assert f.handle("haircut", NOW)[0] is True          # case-insensitive
    assert f.handle("A", NOW)[0] is False               # name too short
    assert f.handle("Linh Tran", NOW)[0] is True
    assert f.handle("call me", NOW)[0] is False         # bad phone
    assert f.handle("+84 912 345 678", NOW)[0] is True
    assert f.handle("tomorrow", NOW)[0] is False        # bad format
    assert f.handle("2027-01-09 10:00", NOW)[0] is False  # past
    assert f.handle("2027-01-17 10:00", NOW)[0] is False  # Sunday
    assert f.handle("2027-01-11 20:00", NOW)[0] is False  # after hours
    ok, reply = f.handle("2027-01-11 14:30", NOW)
    assert ok and f.done and "Booked" in reply
    assert f.booking.service == "Haircut"
    assert "Linh Tran" in f.summary_for_owner()


def test_save_booking_csv(tmp_path):
    f = BookingFlow()
    for msg in ["Massage", "Minh", "0912345678", "2027-01-11 09:00"]:
        f.handle(msg, NOW)
    out = tmp_path / "bookings.csv"
    save_booking(f.booking, out)
    save_booking(f.booking, out)
    rows = list(csv.reader(out.open(encoding="utf-8-sig")))
    assert rows[0] == ["created_at", "service", "name", "phone", "when"]
    assert len(rows) == 3 and rows[1][1] == "Massage"
