import os
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

import web_app
from data_manager import DataManager
from hotel_service import HotelService
from models import Room, cancelled
from voice_service import transcribe


class HotelTests(unittest.TestCase):
    # SUNUM: Her test gecici bir klasorde calisir; gercek veri dosyalarina dokunulmaz.
    # Calistirma: .\venv\Scripts\python.exe -m unittest -v
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.data = DataManager(folder.name)
        self.assertEqual(len(self.data.read("rooms", Room)), 5)
        self.hotel = HotelService(self.data)
        self.assertEqual(len(self.hotel.search()), 5)
        self.data.save("reservations", [])
        self.args = dict(number=201, first="Işıl", last="Güneş", phone="05000000011",
                         start="2026-11-10", end="2026-11-15", guests=2)
        replacement = patch.object(web_app, "service", self.hotel)
        replacement.start()
        self.addCleanup(replacement.stop)
        self.client = web_app.app.test_client()
        with self.client.session_transaction() as session:
            session["token"] = "test"

    def book(self, **changes):
        return self.hotel.reserve(**{**self.args, **changes})

    # ** SUNUM (ONEMLI) ** 5 farkli cakisma reddedilir; cikis gununde baslayan rezervasyon kabul edilir.
    def test_overlap(self):
        self.book()
        for start, end in [(12, 17), (10, 15), (9, 16), (11, 13), (9, 11)]:
            with self.assertRaisesRegex(ValueError, "dolu"):
                self.book(start=f"2026-11-{start:02}", end=f"2026-11-{end:02}")
        self.book(start="2026-11-15", end="2026-11-18")
        self.book(start="2026-11-08", end="2026-11-10")
        self.assertEqual(len({b.code for b in self.hotel.search()}), 3)

    # SUNUM: 5 gece x 4.200 = 21.000 TL. Ozetten sonra fiyat degisirse onay reddedilir.
    def test_price(self):
        preview = self.book(preview=True)
        self.assertEqual((preview.nights, preview.total), (5, 21000))
        self.assertFalse(self.hotel.search())
        self.hotel.save_room(201, "Çift Kişilik", 2, 2000, update=True)
        with self.assertRaisesRegex(ValueError, "Fiyat"):
            self.book(expected=preview.price)

    # SUNUM: Kapasiteden fazla kisi reddedilir; dolu oda uygun odalar listesinde cikmaz.
    def test_capacity(self):
        with self.assertRaisesRegex(ValueError, "kapasite"):
            self.book(guests=3)
        self.book()
        self.assertEqual(len(self.hotel.rooms("Çift Kişilik", "2026-11-10", "2026-11-12", 2)), 1)

    # SUNUM: Hatali girdiler (eksi kisi, 'iki', 30 Subat, olmayan oda, bos ad ...) ValueError verir.
    def test_inputs(self):
        for key, value in (("guests", -1), ("guests", "iki"), ("start", "2026-02-30"),
                           ("end", "2026-11-09"), ("end", "2026-11-10"), ("number", 999),
                           ("phone", "xyz"), ("first", " ")):
            with self.assertRaises(ValueError):
                self.book(**{key: value})
        with self.assertRaises(ValueError):
            self.hotel.get("X")

    # SUNUM: Kayit dosyaya yazilir; yeni bir servis nesnesi ayni kaydi okur. Arama Turkce harf farkini yok sayar.
    def test_persistence(self):
        item = self.book()
        other = HotelService(DataManager(self.data.folder))
        self.assertEqual(other.get(item.code), item)
        self.assertEqual(other.search("ISIL"), [item])
        self.assertRegex(item.code, r"^REZ-2026-[0-9]{4}$")

    # SUNUM: Ayni numara iki kez eklenemez, rezervasyonlu oda silinemez, kapasite dusurulemez.
    def test_room(self):
        self.hotel.save_room(501, "Suit", 4, 4500)
        with self.assertRaises(ValueError):
            self.hotel.save_room(501, "Suit", 4, 4800)
        self.hotel.save_room(501, "Suit", 4, 4800, update=True)
        self.assertEqual(self.book(number=501).price, 4800)
        with self.assertRaises(ValueError):
            self.hotel.delete_room(501)
        with self.assertRaises(ValueError):
            self.hotel.save_room(501, "Suit", 1, 4500, update=True)

    # SUNUM: Guncellemede baska bir dolu odaya gecilemez; tarih kisalinca toplam yeniden hesaplanir.
    def test_update(self):
        item = self.book()
        self.book(number=202)
        with self.assertRaises(ValueError):
            self.book(code=item.code, number=202)
        with self.assertRaises(ValueError):
            self.book(code=item.code, guests=3)
        self.assertEqual(self.book(code=item.code, end="2026-11-12").total, 8400)

    # ** SUNUM (ONEMLI) ** Iptal sonrasi gelir 0 olur, oda yeniden satilabilir, kayit silinmez.
    def test_cancellation(self):
        item = self.book()
        self.assertEqual(self.hotel.stats(item.start)["occupancy"], 20.0)
        self.assertEqual(self.hotel.stats(item.end)["full"], 0)
        self.hotel.cancel(item.code)
        self.assertEqual(self.hotel.get(item.code).status, cancelled)
        stats = self.hotel.stats(item.start)
        self.assertEqual((stats["revenue"], stats["full"], stats["cancelled"]), (0, 0, 1))
        self.book()

    # SUNUM: Giris/cikis listesi, takvimde bos gece, ayni telefonun tek musteri sayilmasi,
    # iptalin aylik gelirden dusmesi.
    def test_reports(self):
        first = self.book()
        self.book(number=202, start="2026-12-01", end="2026-12-03", phone="05000000022", first="Can")
        self.book(start="2026-11-15", end="2026-11-16")  # aynı müşteri, ikinci kayıt
        moves = self.hotel.movements("2026-11-15")
        self.assertEqual(([b.start for b in moves["arrivals"]], [b.code for b in moves["departures"]]),
                         (["2026-11-15"], [first.code]))
        nights, grid = self.hotel.calendar("2026-11-14", 3)
        row = dict((room.number, cells) for room, cells in grid)[201]
        self.assertEqual(nights[0], "2026-11-14")
        self.assertEqual([b.code if b else None for b in row][:1], [first.code])
        self.assertIsNone(row[2])  # 16 Kasım gecesi boş
        people = self.hotel.customer_list()
        self.assertEqual([(p["phone"], p["count"]) for p in people], [("05000000011", 2), ("05000000022", 1)])
        self.hotel.cancel(first.code)
        report = self.hotel.revenue_report()
        self.assertEqual(report["months"], {"2026-11": 4200, "2026-12": 11600})
        self.assertEqual((report["best"], report["average"]), (202, 1.5))
        self.assertEqual(self.hotel.customer_list("ISIL")[0]["spent"], 4200)

    # ** SUNUM (ONEMLI) ** 8 is parcacigi ayni odayi ayni anda almaya calisir; kilit sayesinde yalnizca 1'i basarili olur.
    def test_concurrency(self):
        def attempt(_):
            try:
                self.book()
                return 1
            except ValueError:
                return 0

        with ThreadPoolExecutor(8) as pool:
            self.assertEqual(sum(pool.map(attempt, range(8))), 1)

    # SUNUM: Giris yapmadan /admin acilmaz; yanlis sifrede ayni sayfada hata mesaji cikar.
    def test_admin(self):
        self.assertEqual(self.client.get("/admin").status_code, 302)
        response = self.client.post("/login", data=dict(username="admin", password="!", token="test"),
                                    follow_redirects=True)
        self.assertEqual(response.request.path, "/login")  # ayrı hata sayfası değil, aynı sayfa
        self.assertIn("hatalı", response.get_data(as_text=True))
        self.assertEqual(self.client.get("/admin").status_code, 302)

    # SUNUM: Web uzerinden iki adimli rezervasyon ve iptal.
    def test_web(self):
        form = dict(self.args, token="test")
        self.assertIn("Onayla", self.client.post("/book", data=form).get_data(as_text=True))
        self.assertFalse(self.hotel.search())
        self.client.post("/book", data=dict(form, expected=4200))
        item, = self.hotel.search()
        self.client.post("/cancel", data=dict(code=item.code, token="test"))
        self.assertEqual(self.hotel.get(item.code).status, cancelled)

    # SUNUM: Hata olunca kullanici ayni sayfada kalir ve yazdigi ad silinmez.
    def test_inline_error(self):
        self.book()
        form = dict(self.args, token="test")
        response = self.client.post("/book", data=form, follow_redirects=True)
        page = response.get_data(as_text=True)
        self.assertEqual(response.request.path, "/oda/201")  # kullanıcı oda sayfasında kalır
        self.assertIn("Oda bu tarihlerde dolu.", page)       # uyarı aynı sayfada görünür
        self.assertIn('value="Işıl"', page)                   # yazdığı ad silinmez

    # SUNUM: Ses anahtari yoksa disari hic istek gitmez, tarayicinin ses tanimasina gecilir.
    @patch("voice_service.requests.post")
    def test_fallback(self, post):
        for key in ("", "PLACEHOLDER_REPLACE_WITH_YOUR_API_KEY"):
            with patch.dict(os.environ, VOICE_API_KEY=key):
                response = self.client.post("/api/transcribe")
                self.assertEqual(response.json, dict(fallback=True, language="tr-TR"))
        post.assert_not_called()

    # SUNUM: Ses hizmeti taklit edilir (mock); anahtar sayfaya hic yazilmaz.
    @patch("voice_service.requests.post")
    def test_voice(self, post):
        post.return_value.json.return_value = {"text": "Işıl Güneş."}
        with patch.dict(os.environ, VOICE_API_KEY="test-only", VOICE_API_URL="https://example.invalid"):
            self.assertEqual(transcribe(b"audio"), "Işıl Güneş")
            self.assertNotIn("test-only", self.client.get("/").get_data(as_text=True))


if __name__ == "__main__":
    unittest.main()
