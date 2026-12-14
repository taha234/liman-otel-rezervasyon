import unicodedata
import os
import re
import secrets
from dataclasses import replace
from datetime import date, timedelta

from data_manager import DataManager
from models import Customer, Reservation, Room, active, cancelled, types


# Yönetici girişi: kullanıcı adı admin, şifre .env'deki ADMIN_PASSWORD (yoksa admin).
# SUNUM: Sifre kodda degil, .env dosyasinda (ADMIN_PASSWORD). Masaustu ve web ayni fonksiyonu kullanir.
def authenticate(username, password):
    expected = os.getenv("ADMIN_PASSWORD") or ("" if os.getenv("VERCEL") else "admin")
    return username == "admin" and bool(expected) and password == expected


# Sayı doğrulama: harf, negatif veya sıfır girilirse anlaşılır bir hata mesajı verir.
# SUNUM: re.fullmatch: metnin TAMAMI 1-9 rakam olmali. 'iki', -1 ve 0 reddedilir.
# Kisa devre (or): gecersiz metne int() hic uygulanmaz.
def positive(value, label):
    if not re.fullmatch(r"[0-9]{1,9}", str(value)) or int(value) < 1:
        raise ValueError(f"{label} pozitif tam sayı olmalı (en çok 9 hane).")
    return int(value)


# Tarih doğrulama: YYYY-AA-GG biçiminde gerçek bir tarih olmalı.
# SUNUM: Gecersiz tarih (or. 2026-02-30) Python'un date sinifi tarafindan reddedilir.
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


# Gece sayısı tarihlerden otomatik hesaplanır; kullanıcı ayrıca girmez.
# SUNUM: Gece sayisi = (cikis - giris).days. Kullanici ayrica girmez; sifir veya eksi ise hata.
def stay(start, end, guests):
    nights = (day(end) - day(start)).days
    if nights <= 0:
        raise ValueError("Çıkış tarihi girişten sonra olmalı.")
    return nights, positive(guests, "Kişi sayısı")


# TARİH ÇAKIŞMASI: iki aralık, biri diğeri bitmeden başlıyorsa çakışır.
# Eşitlik yok → çıkış günü yeni misafir girebilir (10–15 ile 15–18 çakışmaz).
# ** SUNUM (EN ONEMLI SATIR) ** Iki tarih araligi cakisiyor mu?
# Esittir YOK (< var, <= yok): cikis gunu gece sayilmaz. 15'inde cikan misafirin odasina
# 15'inde yeni misafir girebilir.
#   Mevcut 10-15, yeni 15-18 -> 15 < 15 yanlis          -> cakisma yok
#   Mevcut 10-15, yeni 12-17 -> 12 < 15 ve 17 > 10 dogru -> CAKISMA
def overlaps(start1, end1, start2, end2):
    return start1 < end2 and end1 > start2


# Verilen tarihlerde dolu olan oda numaralarını KÜME (set) olarak döndürür.
# İptal edilen kayıtlar ve (güncellemede) kaydın kendisi hesaba katılmaz.
# ** SUNUM (ONEMLI) ** Sonuc bir KUME (set): { ... } kume ureteci. Kumede arama cok hizli (O(1)).
# b.status == active -> iptal edilenler sayilmaz; iptal edilen oda hemen yeniden satilabilir.
# exclude -> rezervasyon guncellenirken kayit kendisiyle cakismasin diye kendi kodu haric tutulur.
def occupied(bookings, start, end, exclude=None):
    return {b.number for b in bookings if b.status == active and b.code != exclude
            and overlaps(start, end, b.start, b.end)}


# Listede oda numarasına veya rezervasyon koduna göre arar; yoksa hata verir.
# SUNUM: isinstance ile ayni fonksiyon hem oda hem rezervasyon arar.
def find(items, key):
    for item in items:
        if isinstance(item, Room) and item.number == key:
            return item
        if isinstance(item, Reservation) and item.code == str(key).strip().upper():
            return item
    raise ValueError("Oda veya rezervasyon bulunamadı.")


# Müşteri bilgisi doğrulama: ad/soyad harf olmalı, telefon 10–15 rakam.
# SUNUM: Girdi dogrulama: ad ve soyad yalnizca harf, telefon 10-15 rakam (bosluk, tire, parantez temizlenir).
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


# Aramada büyük/küçük harf ve Türkçe karakter farkını yok sayar (ı/i, ş/s...).
# SUNUM: Aramada buyuk/kucuk harf ve Turkce harf farki yok sayilir: 'isil' yazinca Turkce harfli ad da bulunur.
def normalized(text):
    folded = unicodedata.normalize("NFD", text.casefold().replace("ı", "i"))
    return "".join(c for c in folded if not unicodedata.combining(c))


# Tüm iş kuralları bu sınıfta. Tkinter ve web arayüzü yalnızca bu sınıfın metotlarını çağırır.
# ** SUNUM (ONEMLI) ** Tum is kurallari bu sinifta. Arayuzler (Tkinter ve web) hesap yapmaz, yalnizca bu metotlari cagirir.
# Bu yuzden kurallar bir kez yazildi ve test edilebiliyor.
# Veri yapilari: LISTE -> kayitlar, KUME -> occupied, SOZLUK -> stats['present'] ve customer_list.
class HotelService:
    def __init__(self, data=None):
        self.data = data or DataManager()

    # Uygun oda arama: tarih verilirse dolu odalar ve kapasitesi yetmeyenler elenir.
    # SUNUM: Uygun oda arama: dolu odalar kumesi bir kez hesaplanir, odalar bir kez taranir -> yaklasik O(R + O).
    def rooms(self, kind="", start=None, end=None, guests=None):
        with self.data.transaction() as (rooms, bookings):
            busy, count = set(), 0
            if any(v is not None for v in (start, end, guests)):
                _, count = stay(start, end, guests)
                busy = occupied(bookings, str(start), str(end))
            return [r for r in rooms if (not kind or r.kind == kind)
                    and r.capacity >= count and r.number not in busy]

    # Oda ekleme / güncelleme: aynı numara iki kez eklenemez,
    # kapasite mevcut rezervasyonun kişi sayısının altına düşürülemez.
    def save_room(self, number, kind, capacity, price, update=False):
        number = positive(number, "Oda numarası")
        if kind not in types:
            raise ValueError("Geçerli bir oda tipi seçin.")
        room = Room(number, kind, positive(capacity, "Kapasite"), positive(price, "Fiyat"))
        with self.data.transaction() as (rooms, bookings):
            if update:
                old = find(rooms, number)
                # SUNUM: Kapasite, mevcut rezervasyonun kisi sayisinin altina dusurulemez.
                if any(b.number == number and b.status == active and b.guests > room.capacity
                       for b in bookings):
                    raise ValueError("Kapasite mevcut rezervasyon için yetersiz.")
                rooms[rooms.index(old)] = room
            # SUNUM: Ayni oda numarasi iki kez eklenemez.
            elif any(r.number == number for r in rooms):
                raise ValueError("Bu oda numarası zaten kayıtlı.")
            else:
                rooms.append(room)
            self.data.save("rooms", rooms)

    # Oda silme: aktif rezervasyonu olan oda silinemez.
    def delete_room(self, number):
        number = positive(number, "Oda numarası")
        with self.data.transaction() as (rooms, bookings):
            # SUNUM: Aktif rezervasyonu olan oda silinemez.
            if any(b.number == number and b.status == active for b in bookings):
                raise ValueError("Aktif rezervasyonu bulunan oda silinemez.")
            rooms.remove(find(rooms, number))
            self.data.save("rooms", rooms)

    # Rezervasyon oluşturma / güncelleme. preview=True → kaydetmeden yalnızca özeti hesaplar.
    # expected → özet gösterildikten sonra fiyat değiştiyse kaydı durdurur.
    # ** SUNUM (ONEMLI) ** Rezervasyonun tum adimlari tek fonksiyonda. Masaustu ve web AYNI fonksiyonu kullanir.
    # preview=True -> kaydetmeden ozeti hesaplar; onaydan sonra ayni fonksiyon kaydeder.
    def reserve(self, number, start, end, guests, first, last, phone, code=None,
                preview=False, expected=None):
        person = customer(first, last, phone)
        nights, count = stay(start, end, guests)
        start, end = str(start), str(end)
        with self.data.transaction() as (rooms, bookings):
            # ** SUNUM (ONEMLI) ** Kilit alindi, dosyalar okundu. Ayni anda iki kisi ayni odayi alamaz:
            # ikinci istek bekler, guncel veriyi okur ve cakismayi gorur.
            room = find(rooms, positive(number, "Oda numarası"))
            old = find(bookings, code) if code is not None else None
            if old and old.status != active:
                raise ValueError("İptal edilen kayıt değiştirilemez.")
            # Kontroller sırayla: kapasite → tarih çakışması → fiyat.
            # SUNUM: Kontrol sirasi 1) kapasite: kisi sayisi oda kapasitesini asarsa reddedilir.
            if count > room.capacity:
                raise ValueError("Kişi sayısı oda kapasitesini aşıyor.")
            # ** SUNUM (ONEMLI) ** Kontrol sirasi 2) tarih cakismasi. Yukaridaki overlaps burada kullaniliyor.
            if room.number in occupied(bookings, start, end, old.code if old else None):
                raise ValueError("Oda bu tarihlerde dolu.")
            # ** SUNUM (ONEMLI) ** Kontrol sirasi 3) fiyat. Musteri ozeti gordukten sonra yonetici fiyati degistirirse onay reddedilir.
            # Musteri gordugu fiyattan baska bir fiyat odemez.
            if expected is not None and str(room.price) != str(expected):
                raise ValueError("Fiyat değişti. Özeti yeniden inceleyin.")
            # Yeni kayda kullanılmamış, benzersiz bir REZ-2026-XXXX numarası verilir.
            identifier = old.code if old else ""
            if not old and not preview:
                used = {b.code for b in bookings}
                available = [i for i in range(10000) if f"REZ-2026-{i:04}" not in used]
                if not available:
                    raise ValueError("Rezervasyon numarası kalmadı.")
                # SUNUM: secrets: tahmin edilemez (guvenli) rastgele numara. Kullanilmis numara tekrar verilmez.
                identifier = f"REZ-2026-{secrets.choice(available):04}"
            # Toplam ücret = gece sayısı × gecelik fiyat.
            # SUNUM: Toplam = gece x gecelik fiyat. Fiyat rezervasyona kopyalanir:
            # oda fiyati sonradan degisse de eski rezervasyon etkilenmez.
            item = Reservation(identifier, person, room.number, room.kind, start, end,
                               count, room.price, nights, nights * room.price)
            if not preview:
                if old:
                    bookings[bookings.index(old)] = item
                else:
                    bookings.append(item)
                self.data.save("reservations", bookings)
            return item

    # Rezervasyon sorgulama (numarayla).
    def get(self, code):
        with self.data.transaction() as (_, bookings):
            return find(bookings, code)

    # İptal kaydı silmez: durumu "İptal Edildi" yapar. Oda o tarihlerde yeniden boşalır,
    # gelirden düşer, geçmiş korunur.
    def cancel(self, code):
        with self.data.transaction() as (_, bookings):
            item = find(bookings, code)
            if item.status != active:
                raise ValueError("Rezervasyon zaten iptal edilmiş.")
            # ** SUNUM (ONEMLI) ** Iptal SILMEZ, durumu 'Iptal Edildi' yapar. Gecmis korunur; oda ve gelir hesabi otomatik duzelir.
            # replace(): nesne frozen oldugu icin degistirilmez, yeni bir kopya uretilir.
            bookings[bookings.index(item)] = replace(item, status=cancelled)
            self.data.save("reservations", bookings)

    # Yönetici araması: kod, ad, telefon veya oda numarasının bir kısmıyla.
    # SUNUM: Yonetici aramasi: kod, ad, telefon veya oda numarasinin bir parcasiyla.
    def search(self, query=""):
        with self.data.transaction() as (_, bookings):
            return [b for b in bookings if normalized(query.strip()) in normalized(
                f"{b.code} {b.customer.name} {b.customer.phone} {b.number}")]

    # Seçilen gün için doluluk ve genel istatistikler; hiçbir sayı koda sabit yazılmaz.
    def stats(self, selected):
        selected = str(day(selected))
        with self.data.transaction() as (rooms, bookings):
            valid = [b for b in bookings if b.status == active]
            # O gece otelde kalanlar: oda no → müşteri adı (sözlük). Çıkış günü sayılmaz.
            # ** SUNUM (ONEMLI) ** Sozluk ureteci -> {oda_no: misafir_adi}.
            # b.start <= gun < b.end -> o gece odada kalan var mi? Cikis gunu yine sayilmaz.
            present = {b.number: b.customer.name for b in valid if b.start <= selected < b.end}
            total, full = len(rooms), len(present)
            return dict(total=total, full=full, free=total-full, present=present,
                        # Doluluk oranı = dolu oda / toplam oda × 100; gelir yalnızca aktif kayıtlardan.
                        # SUNUM: Doluluk = dolu / toplam x 100. 'if total else 0' -> oda yoksa sifira bolme hatasi olmaz.
                        occupancy=round(100 * full / total, 1) if total else 0,
                        count=len(bookings), active=len(valid), cancelled=len(bookings)-len(valid),
                        # SUNUM: Musteri sayisi = farkli telefon numaralari (kume tekrarlari atar). Gelir yalnizca aktif kayitlardan.
                        customers=len({b.customer.phone for b in valid}),
                        revenue=sum(b.total for b in valid))

    # Resepsiyon listesi: seçilen gün otele girecek ve otelden çıkacak aktif rezervasyonlar.
    # ** SUNUM (ONEMLI) ** Resepsiyon listesi. Raporlarin hepsi serviste hesaplanir; arayuz yalnizca cizer, bu yuzden test edilebilir.
    def movements(self, selected):
        selected = str(day(selected))
        with self.data.transaction() as (_, bookings):
            valid = [b for b in bookings if b.status == active]
            # SUNUM: start == gun -> o gun GIRIS yapacaklar, end == gun -> o gun CIKIS yapacaklar.
            # Yalnizca aktif kayitlar: iptal edilen misafir gelmeyecek.
            return dict(arrivals=[b for b in valid if b.start == selected],
                        departures=[b for b in valid if b.end == selected])

    # Doluluk takvimi: başlangıçtan itibaren `days` gece için her odanın her gecesi.
    # Hücre o gece kalan rezervasyondur; oda boşsa None.
    def calendar(self, start, days=14):
        first = day(start)
        # SUNUM: timedelta ile baslangictan itibaren 14 gecenin listesi uretilir.
        nights = [str(first + timedelta(days=i)) for i in range(days)]
        with self.data.transaction() as (rooms, bookings):
            valid = [b for b in bookings if b.status == active]
            # ** SUNUM (ONEMLI) ** Her oda x her gece icin next(...) o gece odada kalan rezervasyonu bulur, yoksa None.
            # Kosul b.start <= n < b.end: stats ile AYNI kural, cikis gecesi sayilmaz.
            # Sonuc ic ice liste: [(oda, [rezervasyon veya None, ...]), ...] -> arayuz bunu izgara olarak cizer.
            grid = [(room, [next((b for b in valid if b.number == room.number and b.start <= n < b.end), None)
                            for n in nights]) for room in rooms]
            return nights, grid

    # Müşteri listesi: aynı telefon numarası aynı müşteridir (sözlükte gruplanır).
    # Harcama yalnızca aktif rezervasyonlardan hesaplanır; en çok harcayan en üstte.
    def customer_list(self, query=""):
        # ** SUNUM (ONEMLI) ** SOZLUK: anahtar telefon numarasi. Ayni telefon = ayni musteri.
        groups = {}
        # SUNUM: Mevcut search yeniden kullanilir (kod tekrari yok). Tarihe gore siralanir ki
        # en son kullanilan ad ve son konaklama dogru ciksin.
        for b in sorted(self.search(query), key=lambda b: b.start):
            # SUNUM: setdefault: musteri sozlukte yoksa sifir degerlerle eklenir, varsa mevcut kaydi dondurur.
            entry = groups.setdefault(b.customer.phone, dict(phone=b.customer.phone, count=0, active=0,
                                                             spent=0, nights=0, last=""))
            entry.update(name=b.customer.name, count=entry["count"] + 1)  # en son kayıttaki ad
            # SUNUM: Harcama ve gece yalnizca AKTIF kayitlardan toplanir; iptal edilen para getirmez.
            if b.status == active:
                entry.update(active=entry["active"] + 1, spent=entry["spent"] + b.total,
                             nights=entry["nights"] + b.nights, last=b.start)
        # SUNUM: En cok harcayan en ustte (eksi isaret = buyukten kucuge), esitse ada gore.
        return sorted(groups.values(), key=lambda e: (-e["spent"], e["name"]))

    # Gelir raporu: aya ve oda tipine göre gelir, ortalama konaklama ve en çok kazandıran oda.
    def revenue_report(self):
        # SUNUM: Kilit yalnizca OKURKEN tutulur; hesaplama kilit disinda yapilir, diger istekleri bekletmez.
        with self.data.transaction() as (_, bookings):
            valid = [b for b in bookings if b.status == active]
        # SUNUM: dict.fromkeys(types, 0) -> hic satilmamis oda tipi de grafikte 0 olarak gorunur.
        months, kinds, rooms = {}, dict.fromkeys(types, 0), {}
        for b in valid:
            # SUNUM: b.start[:7] -> '2026-12-14' metninin ilk 7 karakteri '2026-12' = AY anahtari.
            months[b.start[:7]] = months.get(b.start[:7], 0) + b.total
            kinds[b.kind] = kinds.get(b.kind, 0) + b.total
            rooms[b.number] = rooms.get(b.number, 0) + b.total
        # SUNUM: Aylar kronolojik sirada. Ortalama konaklama: 'if valid else 0' -> sifira bolme olmaz.
        # max(rooms, key=rooms.get) -> en cok kazandiran oda numarasi.
        return dict(months=dict(sorted(months.items())), kinds=kinds,
                    average=round(sum(b.nights for b in valid) / len(valid), 1) if valid else 0,
                    best=max(rooms, key=rooms.get) if rooms else None)
