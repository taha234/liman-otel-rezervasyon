# 🎤 Sunum Rehberi: Kod + Arayüz

> **Nasıl kullanılır?** VS Code'da bu dosyayı açın, **Ctrl + Shift + V** ile önizlemeye geçin.
> Her başlıktaki mavi bağlantıya tıklayınca ilgili dosya **tam o satırda** açılır.
> ⭐ işaretli cümleler: **mutlaka söylenmesi gerekenler.**

---

## 0 · Akış (12 dakika)

| Süre | Konu | Ne gösterilecek |
|---|---|---|
| 0–2 | Problem + mimari | `main.py`, masaüstü ana sayfa |
| 2–6 | Kodun kalbi: rezervasyon kuralları | `hotel_service.py` |
| 6–8 | Veri katmanı, modeller | `data_manager.py`, `models.py` |
| 8–10 | Web sitesi (canlı demo) | Tarayıcı + `web_app.py` |
| 10–12 | Masaüstü: ana ekran, müşteri ve yönetici panelleri (koyu tema), ses, testler | Uygulama + `test_hotel.py` |

---

## 1 · Problem ve mimari

⭐ **"Bir oda bugün boş, yarın dolu olabilir. Bu yüzden odada 'dolu' diye bir alan yok; uygunluğu her seferinde istenen tarih aralığından hesaplıyoruz."**

### Katmanlar
```
 Masaüstü (desktop_gui/app.py)    Web (web_app.py + templates/)
              \                     /
               ──► HotelService ◄──         hotel_service.py   ← iş kuralları
                        │
                   DataManager                 data_manager.py    ← JSON dosyaları
                        │
            Room · Customer · Reservation      models.py          ← veri sınıfları
```

### [main.py · satır 25–26](main.py#L25): tek servis, iki arayüz
```python
from web_app import app, service
window = HotelWindow(service)
```
⭐ **"Web sitesinin kullandığı `service` nesnesini masaüstü penceresine de veriyoruz. İki arayüz aynı veriyi görür; masaüstünde yapılan rezervasyon web'de anında görünür."**

### [main.py · satır 32–36](main.py#L32): web sunucusu ayrı iş parçacığında
- `make_server("127.0.0.1", 5000, ...)`: yalnızca bu bilgisayardan erişilir.
- `Thread(target=server.serve_forever, daemon=True)`: sunucu arka planda çalışır, Tkinter penceresi donmaz. `daemon=True` olduğu için pencere kapanınca sunucu da kapanır.

---

## 2 · Kodun kalbi: `hotel_service.py`

### [satır 50: `overlaps`](hotel_service.py#L50): ⭐ EN ÖNEMLİ SATIR
```python
def overlaps(start1, end1, start2, end2):
    return start1 < end2 and end1 > start2
```
⭐ **"İki tarih aralığı çakışıyor mu? Karşılaştırmalarda eşittir yok (`<` var, `<=` yok). Çünkü çıkış günü gece sayılmaz: ayın 15'inde çıkan misafirin odasına 15'inde yeni misafir girebilir."**

Tahtaya çizilebilecek örnek:
```
Mevcut :  10 ────────── 15
Yeni   :              15 ────── 18   → 15 < 15 değil → ÇAKIŞMA YOK ✅
Yeni   :         12 ────── 17        → 12 < 15 ve 17 > 10 → ÇAKIŞMA ❌
```

### [satır 56: `occupied`](hotel_service.py#L56): dolu odalar bir **küme** (set)
```python
return {b.number for b in bookings if b.status == active and b.code != exclude
        and overlaps(start, end, b.start, b.end)}
```
- `{ ... }` küme üreteci: dolu oda numaraları. Kümede arama O(1).
- `b.status == active`: **iptal edilenler sayılmaz**, iptal edilen oda hemen yeniden satılabilir.
- `exclude`: rezervasyonu **güncellerken** kayıt kendisiyle çakışmasın diye kendi kodu hariç tutulur.

### [satır 41: `stay`](hotel_service.py#L41): gece sayısı
`(çıkış - giriş).days`. Sıfır veya negatifse hata verir: "Çıkış tarihi girişten sonra olmalı."

### [satır 136: `reserve`](hotel_service.py#L136): rezervasyonun tüm adımları
| Satır | Ne yapıyor | Söylenecek |
|---|---|---|
| [141](hotel_service.py#L141) | `with self.data.transaction()` | ⭐ "Kilit alınır, dosyalar okunur. Aynı anda iki kişi aynı odayı alamaz." |
| [147](hotel_service.py#L147) | `count > room.capacity` | Kişi sayısı kapasiteyi aşarsa reddedilir |
| [149](hotel_service.py#L149) | `room.number in occupied(...)` | ⭐ "Oda o tarihlerde doluysa reddedilir; az önceki `overlaps` burada kullanılıyor" |
| [151](hotel_service.py#L151) | `expected` kontrolü | ⭐ "Müşteri özeti gördükten sonra yönetici fiyatı değiştirirse onay reddedilir. Müşteri gördüğü fiyattan başka bir fiyat ödemez." |
| [160](hotel_service.py#L160) | `secrets.choice(...)` | `REZ-2026-XXXX` kodu rastgele ve tahmin edilemez |
| `preview=True` | | ⭐ "Aynı fonksiyon önce **kaydetmeden** özeti hesaplar, onaydan sonra kaydeder." |

### [satır 179: `cancel`](hotel_service.py#L179): iptal **silmez**
```python
bookings[bookings.index(item)] = replace(item, status=cancelled)
```
⭐ **"İptal kaydı silmiyoruz, durumunu 'İptal Edildi' yapıyoruz. Geçmiş korunuyor; oda ve gelir hesabı otomatik düzeliyor."**
`replace(...)`: nesne değiştirilemez (`frozen`) olduğu için yeni bir kopya üretilir.

### [satır 194: `stats`](hotel_service.py#L194): yönetici paneli
[Satır 199](hotel_service.py#L199): `b.start <= selected < b.end` → o gün odada kalan var mı? (Çıkış günü yine dahil değil.)
Sözlük üreteci: `{oda_no: misafir_adı}`.

### [satır 72: `customer`](hotel_service.py#L72): girdi doğrulama
Ad/soyad yalnızca harf; telefon 10–15 rakam (düzenli ifade `re.fullmatch`).

---

## 3 · Veri katmanı ve modeller

### [models.py · satır 20](models.py#L20): `@dataclass(frozen=True)`
⭐ **"Room, Customer, Reservation birer dataclass. `frozen=True` ile nesneler değiştirilemez; bu yüzden yanlışlıkla veri bozulmaz."**
- [Satır 45](models.py#L45): `customer: Customer` → **bileşim (composition)**: rezervasyonun içinde bir müşteri nesnesi var.
- [Satır 10–16](models.py#L10): `Record` üst sınıfı → `to_dict` / `from_dict` ile **kalıtım**: JSON'a çevirme kodu bir kere yazıldı.

### [data_manager.py · satır 11](data_manager.py#L11): `lock = RLock()`
Aynı anda gelen istekleri sıraya koyar. Testte **8 eşzamanlı istekten yalnızca 1'i** kaydediliyor ([test_hotel.py · test_concurrency](test_hotel.py#L104)).

### [data_manager.py · satır 66–72](data_manager.py#L66): güvenli kayıt
```python
temp.write_text(content)   # önce geçici dosyaya yaz
temp.replace(target)       # sonra tek hamlede asıl dosyanın yerine koy
```
⭐ **"Yazma yarıda kesilse bile asıl dosya bozulmaz; ya eski hali ya yeni hali kalır."**

### [data_manager.py · satır 14](data_manager.py#L14): 5 kaya odası
Dosya yoksa örnek odalar oluşur ([satır 48](data_manager.py#L48)); varsa dokunulmaz → yeniden başlatınca veriler çoğalmaz.

### [room_catalog.py](room_catalog.py#L35): odaların vitrin bilgisi
⭐ **"Oda adı, açıklaması ve fotoğrafları iş kurallarından ayrı bir modülde. Modelleri değiştirmeden siteyi güzelleştirebildik."**
Katalogda olmayan (yöneticinin sonradan eklediği) oda için varsayılan metin üretilir.

---

## 4 · Web sitesi: `web_app.py` + `templates/`

### Canlı demo sırası
1. **Ana sayfa:** balon fotoğraflı kapak, arama çubuğu, 5 oda kartı.
2. Tarih seç → **"Uygun oda ara"** → kartlarda toplam fiyat görünür (`3 gece · 25.500 TL`).
3. Bir odaya tıkla → **3 fotoğraflı galeri** (küçüğe tıkla, büyükle yer değiştirir).
4. Sağdaki kartta tarih değiştir → **canlı tutar** hesaplanır.
   Aşağı kaydır → **Konum**: Göreme haritası, logolu işaretçi, mesafeler. Haritaya tıkla → Google Haritalar açılır. (Harita görseli projede kayıtlı, internet olmadan da görünür.)
5. **🎙 Adı sesle gir** → adınızı söyleyin → Ad/Soyad kutuları dolar.
6. **Özeti gör** → **Onayla** → `REZ-2026-XXXX` kodu.
7. Aynı odayı **çakışan tarihle** dene → sayfa değişmeden üstte kırmızı uyarı: "Oda bu tarihlerde dolu." Yazılan ad-soyad silinmez ✅
8. **Çıkış gününde** başlayan tarihle dene → kabul edilir ✅

### Kod
| Satır | Söylenecek |
|---|---|
| [34 · `protect`](web_app.py#L34) | ⭐ "Her POST isteğinde CSRF jetonu kontrol edilir; `/admin` oturum açmadan açılmaz." |
| [59 · `failure`](web_app.py#L59) | ⭐ "Hata olunca ayrı bir hata sayfası açmıyoruz: uyarı aynı sayfanın üstünde bildirim olarak çıkıyor, kullanıcının yazdıkları silinmiyor. Hangi sayfaya dönüleceğine [`back_to`](web_app.py#L45) karar veriyor." |
| [81 · `page`](web_app.py#L81) | Her görünümün kendi şablonu var (`templates/home.html`, `room.html`…), hepsi `base.html`'i genişletir. |
| [90 · `home`](web_app.py#L90) | Tarih varsa `service.rooms(...)` yalnızca **uygun** odaları döndürür. |
| [100 · `room_page`](web_app.py#L100) | `/oda/301` → oda detay sayfası. |
| [108 · `book`](web_app.py#L108) | ⭐ "İlk gönderimde `preview=True` ile özet, ikinci gönderimde `expected` fiyatla kayıt. Masaüstüyle **aynı** `reserve` fonksiyonu." |
| [20 · `tl` filtresi](web_app.py#L20) | `21000` → `21.000 TL` |

Şablon dosyaları: [templates/_macros.html](templates/_macros.html) içindeki `editor` makrosu rezervasyon formunu hem müşteri hem yönetici sayfasında üretir. Kod tekrarı yok.

---

## 5 · Masaüstü: müşteri ve yönetici panelleri (`desktop_gui/app.py`)

⭐ **"Program bir ana giriş ekranıyla açılır: Müşteri Paneli veya Yönetici Girişi. Her kullanıcı yalnızca kendi panelinin sayfalarını açabilir. Web sitesi de aynı `HotelService` nesnesini kullandığı için iki taraftaki rezervasyonlar birbirinde anında görünür."**

### Demo
1. **Ana ekran:** iki kart, Müşteri Paneli ve Yönetici Girişi.
2. **Müşteri Paneli → Odalar:** 5 oda kartı. Bir karta tıkla → o oda seçili **Rezervasyon Yap** açılır.
3. **Rezervasyon Yap:** tarih + kişi → uygun odaları ara → ad, soyad, telefon (🎙 sesle ad) → özet (gece × fiyat) → onay → rezervasyon numarası verilir ve **Rezervasyon Sorgula** ekranında açılır.
4. Aynı odayı çakışan tarihle dene → "Oda bu tarihlerde dolu." Kapasiteden fazla kişi → hata. Program kapanmaz.
5. **Rezervasyon Sorgula:** numarayla kayıt + durum → **İptal et** → durum "İptal Edildi", oda yeniden boş.
6. **← Ana ekrana dön** → **Yönetici Girişi:** önce yanlış şifre (hata), sonra `admin` / `admin`.
7. **Genel Bakış, Günlük Özet** (seçilen gün kim kalıyor, doluluk %), **Rezervasyonlar** (ara, güncelle, iptal), **Müşteriler, Oda Yönetimi, Gelir ve İstatistik**.
8. Sol alttaki **☾ Koyu tema**. **Çıkış yap** → ana ekrana döner.

### Kod
| Satır | Söylenecek |
|---|---|
| [28 · `themes`](desktop_gui/app.py#L28) | ⭐ "Açık ve koyu temanın tüm renkleri tek bir sözlükte. Arayüz kodu renk bilmez, sözlükten okur." |
| [57 · `guest_menu` / `admin_menu`](desktop_gui/app.py#L57) | İki panelin menüleri ayrı listeler. |
| [184 · `register_theme`](desktop_gui/app.py#L184) | İki tema ttkbootstrap'e tanıtılır (düğme, tablo, giriş kutuları için). |
| [201 · `on_resize`](desktop_gui/app.py#L201) | ⭐ "Pencere büyüyünce yazılar ve boşluklar aynı oranda büyür. Ölçek = pencere boyutu ÷ tasarım boyutu (1200×800)." |
| [235 · `toggle_theme`](desktop_gui/app.py#L235) | Tema değişir, `tema.txt`'ye yazılır, sayfa yeniden çizilir. |
| [243 · `show`](desktop_gui/app.py#L243) | ⭐ "Tek bir gezinti fonksiyonu: Frame'ler değişir, yeni pencere açılmaz. Önce yetki kontrolü, sonra `getattr(self, name)()` ile sayfa çizilir." |
| [247 · `allowed`](desktop_gui/app.py#L247) | ⭐ **Yetki ayrımı:** "Müşteri yönetici sayfası isterse kendi paneline döner; giriş yapmamış biri yönetici sayfasını açamaz." |
| [313 · `start`](desktop_gui/app.py#L313) | Ana giriş ekranı: iki panel seçeneği. |
| [338 · `guest_home`](desktop_gui/app.py#L338) | Müşterinin oda listesi (numara, tip, kapasite, gecelik fiyat). |
| [356 · `lookup`](desktop_gui/app.py#L356) | Numarayla sorgulama ve iptal. Olmayan numara → `ValueError` → mesaj kutusu. |
| [451 · `confirm`](desktop_gui/app.py#L451) | Önce `preview=True` ile özet, onayda kayıt. Müşteri onaylayınca rezervasyon numarası gösterilir. |
| [484 · `mic`](desktop_gui/app.py#L484) | ⭐ "Ses kaydı ayrı bir **iş parçacığında** (`Thread`) alınır; arayüz donmaz. Sonuç `Queue` ile aktarılır." |
| [517 · `login`](desktop_gui/app.py#L517) / [529 · `sign_in`](desktop_gui/app.py#L529) | Şifre `authenticate` ile kontrol edilir (web ile aynı fonksiyon). Yanlışsa panel açılmaz. |
| [536 · `logout`](desktop_gui/app.py#L536) | Yönetici çıkışı ve müşteri dönüşü ana ekrana gider. |

---

## 6 · Sesli giriş: `voice_service.py`

| Satır | Söylenecek |
|---|---|
| [15 · `configured`](voice_service.py#L15) | `.env` dosyasında anahtar var mı? Anahtar **kodda değil**, `.env` dosyasında; `.gitignore` sayesinde GitHub'a gitmez. |
| [41 · Gemini isteği](voice_service.py#L41) | Ses kaydı Google Gemini'ye gönderilir; yalnızca **ad ve soyadı** döndürmesi istenir. |
| [62 · `listen`](voice_service.py#L62) | Masaüstünde mikrofondan 5 saniye kayıt (`sounddevice`). |

Anahtar yoksa web sitesi tarayıcının kendi Türkçe ses tanımasına geçer ([static/voice.js](static/voice.js)).

---

## 7 · Testler: `test_hotel.py`

Terminalde: `.\venv\Scripts\python.exe -m unittest -v` → **14 test, hepsi geçiyor**.

| Test | Neyi kanıtlar |
|---|---|
| [test_overlap](test_hotel.py#L35) | 5 farklı çakışma reddedilir, çıkış gününde giriş kabul edilir |
| [test_price](test_hotel.py#L44) | 5 gece × 4.200 = 21.000 TL; fiyat değişirse onay reddedilir |
| [test_concurrency](test_hotel.py#L104) | 8 eşzamanlı istekten yalnızca 1'i kaydedilir |
| [test_cancellation](test_hotel.py#L94) | İptal sonrası gelir 0, oda yeniden satılabilir |

---

## 8 · Hocanın sorabileceği sorular

1. **Odada neden "dolu" alanı yok?** Bir oda bugün dolu, yarın boş olabilir. Uygunluk tarihe bağlı olduğu için her seferinde hesaplanıyor.
2. **Karşılaştırmada neden eşittir yok?** Çıkış günü gece sayılmaz; aynı gün yeni misafir girebilir.
3. **İki kişi aynı anda onaylarsa?** `RLock` ile ikinci istek ilkinin bitmesini bekler, güncel dosyayı okur ve çakışmayı görür.
4. **İptal neden silmiyor?** Geçmiş korunur; aktif filtresi odayı açar ve geliri düzeltir.
5. **Liste, sözlük, küme nerede?** Kayıtlar listede, dolu oda numaraları kümede (`occupied`), konaklayan misafirler sözlükte (`stats` → `present`).
6. **Fiyat değişirse eski rezervasyon etkilenir mi?** Hayır; her rezervasyon kendi fiyatını ve toplamını saklar.
7. **Neden dataclass ve frozen?** Daha az kod, otomatik `__init__`/`__eq__`; değiştirilemez nesneler yanlışlıkla bozulmaz.
8. **API anahtarı nerede?** `.env` dosyasında, `.gitignore` ile depodan hariç.
9. **Arama ne kadar hızlı?** R rezervasyon, O oda için yaklaşık O(R + O): bir kez dolu kümesi kurulur, odalar bir kez taranır.
10. **Fotoğraflar nereden?** Creative Commons lisanslı (Flickr / Wikimedia). Yazar ve lisanslar sitenin altındaki "Görsel kaynakları" bölümünde.

---

## ⌨️ VS Code kısayolları

| Kısayol | İş |
|---|---|
| **Ctrl + G** | Satıra git |
| **F12** | Tanıma git (`occupied` üzerinde → `overlaps`'a atla) |
| **Shift + F12** | Nerelerde kullanılıyor (`reserve` → web ve masaüstü) |
| **Ctrl + Shift + O** | Dosyadaki fonksiyon listesi |
| **Ctrl + K, Z** | Zen modu (yalnızca kod) |
| **F5** | Uygulamayı başlat |
