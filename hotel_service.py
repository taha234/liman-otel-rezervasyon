import unicodedata
import os
import re
import secrets
from dataclasses import replace
from datetime import date, timedelta

from data_manager import DataManager
from models import Customer, Reservation, Room, active, cancelled, types


def authenticate(username, password):
    expected = os.getenv("ADMIN_PASSWORD") or ("" if os.getenv("VERCEL") else "admin123")
    return username == "admin" and bool(expected) and password == expected


def positive(value, label):
    if not re.fullmatch(r"[0-9]{1,9}", str(value)) or int(value) < 1:
        raise ValueError(f"{label} pozitif tam sayı olmalı (en çok 9 hane).")
    return int(value)


def day(value):
    try:
        parsed = date.fromisoformat(str(value))
        if str(parsed) == str(value):
            return parsed
    except ValueError:
        pass
    raise ValueError("Geçerli bir tarih girin (YYYY-AA-GG).")


def defaults():
    return dict(start=str(date.today()), end=str(date.today() + timedelta(days=2)), guests="2")


def stay(start, end, guests):
    nights = (day(end) - day(start)).days
    if nights <= 0:
        raise ValueError("Çıkış tarihi girişten sonra olmalı.")
    return nights, positive(guests, "Kişi sayısı")


def overlaps(start1, end1, start2, end2):
    return start1 < end2 and end1 > start2


def occupied(bookings, start, end, exclude=None):
    return {b.number for b in bookings if b.status == active and b.code != exclude
            and overlaps(start, end, b.start, b.end)}


def find(items, key):
    for item in items:
        if isinstance(item, Room) and item.number == key:
            return item
        if isinstance(item, Reservation) and item.code == str(key).strip().upper():
            return item
    raise ValueError("Oda veya rezervasyon bulunamadı.")


def customer(first, last, phone):
    first, last = str(first or "").strip(), str(last or "").strip()
    for name in (first, last):
        if not 1 <= len(name) <= 60 or not name[0].isalpha() or any(
                not c.isalpha() and c not in " '-’" for c in name):
            raise ValueError("Ad ve soyadı harflerle girin (en çok 60 karakter).")
    phone = re.sub(r"[ ()-]", "", str(phone))
    if not re.fullmatch(r"\+?[0-9]{10,15}", phone):
        raise ValueError("Telefon 10–15 rakam içermeli.")
    return Customer(first, last, phone)


def normalized(text):
    folded = unicodedata.normalize("NFD", text.casefold().replace("ı", "i"))
    return "".join(c for c in folded if not unicodedata.combining(c))


class HotelService:
    def __init__(self, data=None):
        self.data = data or DataManager()

    def rooms(self, kind="", start=None, end=None, guests=None):
        with self.data.transaction() as (rooms, bookings):
            busy, count = set(), 0
            if any(v is not None for v in (start, end, guests)):
                _, count = stay(start, end, guests)
                busy = occupied(bookings, str(start), str(end))
            return [r for r in rooms if (not kind or r.kind == kind)
                    and r.capacity >= count and r.number not in busy]

    def save_room(self, number, kind, capacity, price, update=False):
        number = positive(number, "Oda numarası")
        if kind not in types:
            raise ValueError("Geçerli bir oda tipi seçin.")
        room = Room(number, kind, positive(capacity, "Kapasite"), positive(price, "Fiyat"))
        with self.data.transaction() as (rooms, bookings):
            if update:
                old = find(rooms, number)
                if any(b.number == number and b.status == active and b.guests > room.capacity
                       for b in bookings):
                    raise ValueError("Kapasite mevcut rezervasyon için yetersiz.")
                rooms[rooms.index(old)] = room
            elif any(r.number == number for r in rooms):
                raise ValueError("Bu oda numarası zaten kayıtlı.")
            else:
                rooms.append(room)
            self.data.save("rooms", rooms)

    def delete_room(self, number):
        number = positive(number, "Oda numarası")
        with self.data.transaction() as (rooms, bookings):
            if any(b.number == number and b.status == active for b in bookings):
                raise ValueError("Aktif rezervasyonu bulunan oda silinemez.")
            rooms.remove(find(rooms, number))
            self.data.save("rooms", rooms)

    def reserve(self, number, start, end, guests, first, last, phone, code=None,
                preview=False, expected=None):
        person = customer(first, last, phone)
        nights, count = stay(start, end, guests)
        start, end = str(start), str(end)
        with self.data.transaction() as (rooms, bookings):
            room = find(rooms, positive(number, "Oda numarası"))
            old = find(bookings, code) if code is not None else None
            if old and old.status != active:
                raise ValueError("İptal edilen kayıt değiştirilemez.")
            if count > room.capacity:
                raise ValueError("Kişi sayısı oda kapasitesini aşıyor.")
            if room.number in occupied(bookings, start, end, old.code if old else None):
                raise ValueError("Oda bu tarihlerde dolu.")
            if expected is not None and str(room.price) != str(expected):
                raise ValueError("Fiyat değişti. Özeti yeniden inceleyin.")
            identifier = old.code if old else ""
            if not old and not preview:
                used = {b.code for b in bookings}
                available = [i for i in range(10000) if f"REZ-2026-{i:04}" not in used]
                if not available:
                    raise ValueError("Rezervasyon numarası kalmadı.")
                identifier = f"REZ-2026-{secrets.choice(available):04}"
            item = Reservation(identifier, person, room.number, room.kind, start, end,
                               count, room.price, nights, nights * room.price)
            if not preview:
                if old:
                    bookings[bookings.index(old)] = item
                else:
                    bookings.append(item)
                self.data.save("reservations", bookings)
            return item

    def get(self, code):
        with self.data.transaction() as (_, bookings):
            return find(bookings, code)

    def cancel(self, code):
        with self.data.transaction() as (_, bookings):
            item = find(bookings, code)
            if item.status != active:
                raise ValueError("Rezervasyon zaten iptal edilmiş.")
            bookings[bookings.index(item)] = replace(item, status=cancelled)
            self.data.save("reservations", bookings)

    def search(self, query=""):
        with self.data.transaction() as (_, bookings):
            return [b for b in bookings if normalized(query.strip()) in normalized(
                f"{b.code} {b.customer.name} {b.customer.phone} {b.number}")]

    def stats(self, selected):
        selected = str(day(selected))
        with self.data.transaction() as (rooms, bookings):
            valid = [b for b in bookings if b.status == active]
            present = {b.number: b.customer.name for b in valid if b.start <= selected < b.end}
            total, full = len(rooms), len(present)
            return dict(total=total, full=full, free=total-full, present=present,
                        occupancy=round(100 * full / total, 1) if total else 0,
                        count=len(bookings), active=len(valid), cancelled=len(bookings)-len(valid),
                        customers=len({b.customer.phone for b in valid}),
                        revenue=sum(b.total for b in valid))
