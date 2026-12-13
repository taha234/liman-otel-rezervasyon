import json
import os
from contextlib import contextmanager
from datetime import date, timedelta
from pathlib import Path
from threading import RLock

from models import Customer, Reservation, Room, types

lock = RLock()


def sample_rooms():
    rates = [(1, 1250), (2, 1850), (4, 2650), (3, 3900)]
    return [Room(floor * 100 + index, types[floor - 1], capacity, price)
            for floor, (capacity, price) in enumerate(rates, 1)
            for index in range(1, 4)]


def sample_bookings(rooms):
    result = []
    names = ["Ece Kaya", "Deniz Akın", "İpek Aras", "Mert Yalın", "Ada Eren"]
    for i, (name, offset) in enumerate(zip(names, [-2, -1, 0, 2, 5])):
        if not rooms:
            break
        room = rooms[(i * 3) % len(rooms)]
        start = date.today() + timedelta(days=offset)
        end = start + timedelta(days=3)
        if any(b.number == room.number and b.end > str(start) for b in result):
            continue
        person = Customer(*name.split(), f"0500000000{i}")
        result.append(Reservation(f"REZ-2026-{i+1:04}", person, room.number,
                                  room.kind, str(start), str(end), min(2, room.capacity),
                                  room.price, 3, 3 * room.price))
    return result


class DataManager:
    def __init__(self, folder=None):
        default = "/tmp/otel" if os.getenv("VERCEL") else Path(__file__).parent / "data"
        self.folder = Path(folder or default)
        with lock:
            self.folder.mkdir(parents=True, exist_ok=True)
            if not self.path("rooms").exists():
                self.save("rooms", sample_rooms())
            if not self.path("reservations").exists():
                self.save("reservations", sample_bookings(self.read("rooms", Room)))

    def path(self, name):
        return self.folder / f"{name}.json"

    def read(self, name, model):
        try:
            rows = json.loads(self.path(name).read_text(encoding="utf8"))
            return [model.from_dict(row) for row in rows]
        except (ValueError, TypeError, KeyError, RecursionError) as error:
            raise ValueError("Veri dosyası bozuk. Yedeği kontrol edin.") from error

    def save(self, name, items):
        with lock:
            target = self.path(name)
            temp = target.with_suffix(".tmp")
            content = json.dumps([item.to_dict() for item in items], ensure_ascii=False, indent=2)
            temp.write_text(content, encoding="utf8")
            temp.replace(target)

    @contextmanager
    def transaction(self):
        with lock:
            yield self.read("rooms", Room), self.read("reservations", Reservation)
