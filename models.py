from dataclasses import asdict, dataclass

# Oda tipleri ve rezervasyon durumları sabit olarak tek yerde tutulur.
# SUNUM: Sabitler tek yerde (tuple). Oda tipleri degisirse yalnizca burasi degisir.
types = ("Tek Kişilik", "Çift Kişilik", "Aile", "Suit")
active = "Aktif"
cancelled = "İptal Edildi"


# Ortak üst sınıf (kalıtım): her kayıt sözlüğe çevrilip JSON'a yazılabilir ve geri okunabilir.
# ** SUNUM (ONEMLI) ** KALITIM. Room, Customer ve Reservation bu siniftan turer.
# JSON'a cevirme kodu (to_dict / from_dict) bir kez yazildi, uc sinif da kullanir.
class Record:
    def to_dict(self):
        return asdict(self)

    @classmethod
    def from_dict(cls, row):
        # SUNUM: cls(**row): sozlugun anahtarlari parametre adlarina eslenir.
        # @classmethod: nesne olmadan, sinif uzerinden cagrilir (Room.from_dict(...)).
        return cls(**row)


# ** SUNUM (ONEMLI) ** @dataclass(frozen=True): __init__ ve __eq__ otomatik yazilir.
# frozen -> nesne sonradan degistirilemez, veri yanlislikla bozulmaz.
# Odada 'dolu' diye bir alan YOK: doluluk her seferinde tarihten hesaplanir.
# Oda: numara, tip, kapasite ve gecelik fiyat. frozen=True → nesne sonradan değiştirilemez.
@dataclass(frozen=True)
class Room(Record):
    number: int
    kind: str
    capacity: int
    price: int


# Müşteri: ad, soyad, telefon.
@dataclass(frozen=True)
class Customer(Record):
    first: str
    last: str
    phone: str

    # Ad ve soyadı birleştiren hesaplanmış alan (property).
    # SUNUM: @property: metot ama alan gibi kullanilir -> musteri.name (parantez yok).
    @property
    def name(self):
        return f"{self.first} {self.last}"


# Rezervasyon: kim, hangi oda, hangi tarihler, kaç gece, toplam ücret ve durum.
@dataclass(frozen=True)
class Reservation(Record):
    code: str
    # ** SUNUM (ONEMLI) ** BILESIM (composition): rezervasyonun icinde bir Customer nesnesi var.
    customer: Customer
    number: int
    kind: str
    start: str
    end: str
    guests: int
    price: int
    nights: int
    total: int
    # SUNUM: Varsayilan deger: yeni rezervasyon 'Aktif' baslar. Iptal edilince durum degisir, kayit silinmez.
    status: str = active

    @classmethod
    def from_dict(cls, row):
        # İç içe müşteri sözlüğü de Customer nesnesine çevrilir.
        # SUNUM: Ic ice JSON: musteri sozlugu once Customer nesnesine cevrilir, sonra rezervasyon olusur.
        return cls(**{**row, "customer": Customer.from_dict(row["customer"])})
