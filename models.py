from dataclasses import asdict, dataclass

types = ("Tek Kişilik", "Çift Kişilik", "Aile", "Suit")
active = "Aktif"
cancelled = "İptal Edildi"


class Record:
    def to_dict(self):
        return asdict(self)

    @classmethod
    def from_dict(cls, row):
        return cls(**row)


@dataclass(frozen=True)
class Room(Record):
    number: int
    kind: str
    capacity: int
    price: int


@dataclass(frozen=True)
class Customer(Record):
    first: str
    last: str
    phone: str

    @property
    def name(self):
        return f"{self.first} {self.last}"


@dataclass(frozen=True)
class Reservation(Record):
    code: str
    customer: Customer
    number: int
    kind: str
    start: str
    end: str
    guests: int
    price: int
    nights: int
    total: int
    status: str = active

    @classmethod
    def from_dict(cls, row):
        return cls(**{**row, "customer": Customer.from_dict(row["customer"])})
