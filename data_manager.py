import json
import os
from contextlib import contextmanager
from datetime import date, timedelta
from pathlib import Path
from threading import RLock

from models import Customer, Reservation, Room, types

# Kilit: aynı anda iki işlem dosyaya yazamaz (iki kişi aynı odayı aynı anda alamaz).
# ** SUNUM (ONEMLI) ** Kilit ayni anda gelen istekleri siraya koyar.
# Testte 8 eszamanli istekten yalnizca 1'i kaydedilir (test_hotel.py -> test_concurrency).
# RLock (yeniden girilebilir): ayni is parcacigi kilidi tekrar alabilir; transaction icinden save cagrilabilir.
lock = RLock()


def sample_rooms():
    # (oda no, tip, kapasite, gecelik fiyat): Kapadokya'daki 5 kaya odası
    return [Room(101, types[0], 1, 2400), Room(102, types[1], 2, 3600),
            Room(201, types[1], 2, 4200), Room(202, types[2], 4, 5800),
            Room(301, types[3], 3, 8500)]


# İlk açılışta denemek için örnek rezervasyonlar (bugüne göre tarihli).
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


# Dosya katmanı: odalar ve rezervasyonlar data/ klasöründeki JSON dosyalarında saklanır.
class DataManager:
    def __init__(self, folder=None):
        default = "/tmp/otel" if os.getenv("VERCEL") else Path(__file__).parent / "data"
        self.folder = Path(folder or default)
        with lock:
            self.folder.mkdir(parents=True, exist_ok=True)
            # Dosyalar yoksa örnek verilerle oluşturulur; varsa mevcut kayıtlar kullanılır.
            # SUNUM: Dosya varsa dokunulmaz -> program yeniden baslatilinca ornek veriler cogalmaz.
            if not self.path("rooms").exists():
                self.save("rooms", sample_rooms())
            if not self.path("reservations").exists():
                self.save("reservations", sample_bookings(self.read("rooms", Room)))

    def path(self, name):
        return self.folder / f"{name}.json"

    # JSON dosyasını okur, her satırı ilgili sınıfın nesnesine çevirir.
    def read(self, name, model):
        try:
            rows = json.loads(self.path(name).read_text(encoding="utf8"))
            # SUNUM: Liste ureteci: her JSON satiri ilgili sinifin nesnesine cevrilir.
            # model parametresi Room veya Reservation olabilir: ayni fonksiyon iki sinif icin calisir.
            return [model.from_dict(row) for row in rows]
        # SUNUM: Dosya bozuksa program cokmez; anlasilir bir mesaj verilir.
        except (ValueError, TypeError, KeyError, RecursionError) as error:
            raise ValueError("Veri dosyası bozuk. Yedeği kontrol edin.") from error

    # Önce geçici .tmp dosyasına yazar, sonra asıl dosyayla değiştirir:
    # yazma yarıda kesilse bile eski dosya bozulmaz.
    def save(self, name, items):
        with lock:
            target = self.path(name)
            temp = target.with_suffix(".tmp")
            # SUNUM: ensure_ascii=False -> Turkce karakterler dosyada okunur kalir. indent=2 -> elle okunabilir JSON.
            content = json.dumps([item.to_dict() for item in items], ensure_ascii=False, indent=2)
            # ** SUNUM (ONEMLI) ** Guvenli kayit: once gecici .tmp dosyasina yaz, sonra tek hamlede asil dosyanin yerine koy.
            # Yazma yarida kesilse bile asil dosya bozulmaz: ya eski hali ya yeni hali kalir.
            temp.write_text(content, encoding="utf8")
            temp.replace(target)

    # Kilit altında güncel odaları ve rezervasyonları verir; tüm kontroller bu blokta yapılır.
    # ** SUNUM (ONEMLI) ** with self.data.transaction() as (rooms, bookings):
    # kilit alinir, guncel dosyalar okunur; blok bitene kadar (hata olsa bile) kilit tutulur.
    # yield: okunan veriyi with blogunun icine verir.
    @contextmanager
    def transaction(self):
        with lock:
            yield self.read("rooms", Room), self.read("reservations", Reservation)
