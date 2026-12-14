<div align="center">

# ⚓ Liman — Mini Otel Rezervasyon Sistemi

**Tarih aralığına göre oda uygunluğu hesaplayan, masaüstü ve web arayüzlü küçük ölçekli otel yönetim uygulaması**

[![Testler](https://github.com/taha234/liman-otel-rezervasyon/actions/workflows/tests.yml/badge.svg)](https://github.com/taha234/liman-otel-rezervasyon/actions/workflows/tests.yml)
![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3.x-000000?logo=flask&logoColor=white)
![Tkinter](https://img.shields.io/badge/Masaüstü-Tkinter%20%2B%20ttkbootstrap-1abc9c)
![Vercel](https://img.shields.io/badge/Deploy-Vercel-000000?logo=vercel&logoColor=white)

<img src="assets/screenshots/calendar.png" alt="Liman doluluk takvimi" width="720">

*Python Programlama dersi projesi · Aralık 2026 · Grup 3*

| Ad Soyad | Öğrenci numarası |
|---|---|
| Taha Demir | 171425018 |
| Halil Şahin | 170425002 |
| Omar Huseynzade | 170425906 |

</div>

---

## 📌 İçindekiler

- [Proje hakkında](#-proje-hakkında)
- [Özellikler](#-özellikler)
- [Ekran görüntüleri](#-ekran-görüntüleri)
- [Mimari](#-mimari)
- [Kurulum](#-kurulum)
- [Sesli giriş](#-sesli-giriş)
- [Web sürümü (Vercel)](#-web-sürümü-vercel)
- [Testler](#-testler)
- [Proje yapısı](#-proje-yapısı)
- [Dokümantasyon](#-dokümantasyon)

## 🏨 Proje hakkında

Bir oda farklı tarihlerde farklı müşterilere verilebilir. Bu yüzden Liman, oda uygunluğunu "şu an dolu mu?" sorusuyla değil, **istenen tarih aralığı ve kişi sayısıyla** birlikte hesaplar.

- Aynı oda için kesişen iki aktif konaklama oluşmaz; **çıkış gününde yeni giriş** kabul edilir.
- İptal edilen tarihler hemen yeniden satılabilir, iptal geçmişi saklanır.
- Eş zamanlı talepler sırayla değerlendirilir: aynı oda ve tarih için yapılan **8 eş zamanlı istekten yalnızca 1'i** kaydedilir.
- Ücret, onaydan **önce** gece sayısıyla birlikte açıkça gösterilir.

## ✨ Özellikler

<table>
<tr>
<td width="50%" valign="top">

### 👤 Müşteri (web sitesi)
- Fotoğraflı oda sayfaları: numara, tip, kapasite ve fiyat
- Tarih + kişi sayısı + oda tipine göre uygunluk arama
- Ad, soyad ve telefon doğrulamalı rezervasyon
- `REZ-2026-0001` biçiminde tekil rezervasyon kodu
- Kodla sorgulama ve onaylı iptal
- 🎙️ Ad-soyad için sesli giriş

</td>
<td width="50%" valign="top">

### 🔐 Yönetici paneli (masaüstü)
- Program doğrudan parola korumalı personel girişiyle açılır
- 📅 Doluluk takvimi: 5 oda × 14 gece, tıklayınca rezervasyon açılır
- Günlük özet ve resepsiyon listesi (o gün girenler / çıkanlar)
- Rezervasyon listeleme, durum filtresi, ekleme, düzenleme, iptal
- Telefon numarasına göre gruplanmış müşteri listesi ve harcamalar
- 📊 Aylık ve oda tipine göre gelir grafikleri
- Sıralanabilir tablolar ve 📥 Excel'e (CSV) aktarma
- Oda ekleme, düzenleme, silme (aktif kayıt koruması)
- Açık / koyu tema

</td>
</tr>
</table>

## 🖼️ Ekran görüntüleri

<table>
<tr>
<td align="center"><img src="assets/screenshots/home.png" alt="Genel bakış"><br><b>Genel bakış</b></td>
<td align="center"><img src="assets/screenshots/daily.png" alt="Günlük özet"><br><b>Günlük özet ve resepsiyon listesi</b></td>
</tr>
<tr>
<td align="center"><img src="assets/screenshots/booking.png" alt="Yeni rezervasyon"><br><b>Yeni rezervasyon</b></td>
<td align="center"><img src="assets/screenshots/confirmation.png" alt="Rezervasyon onayı"><br><b>Rezervasyon onayı</b></td>
</tr>
<tr>
<td align="center"><img src="assets/screenshots/rooms.png" alt="Oda yönetimi"><br><b>Oda yönetimi</b></td>
<td align="center"><img src="assets/screenshots/login.png" alt="Personel girişi"><br><b>Personel girişi</b></td>
</tr>
<tr>
<td align="center"><img src="assets/screenshots/bookings.png" alt="Rezervasyonlar"><br><b>Rezervasyonlar</b></td>
<td align="center"><img src="assets/screenshots/revenue.png" alt="Gelir"><br><b>Gelir grafikleri</b></td>
</tr>
<tr>
<td align="center"><img src="assets/screenshots/customers.png" alt="Müşteriler"><br><b>Müşteri listesi</b></td>
<td align="center"><img src="assets/screenshots/calendar.png" alt="Doluluk takvimi"><br><b>Doluluk takvimi</b></td>
</tr>
</table>

<details>
<summary><b>🌐 Web arayüzü</b></summary>
<br>
<img src="assets/screenshots/web.png" alt="Web arayüzü" width="720">
<img src="assets/screenshots/web_room.png" alt="Oda sayfası" width="720">
</details>

## 🧱 Mimari

Müşteriler web sitesini, otel personeli masaüstü yönetici panelini kullanır. İki arayüz aynı iş katmanını paylaşır; kurallar tek bir yerde uygulanır.

```mermaid
flowchart LR
    GUI["🖥️ desktop_gui/app.py<br/>Tkinter + ttkbootstrap"] --> S
    WEB["🌐 web_app.py<br/>Flask"] --> S
    API["☁️ api/index.py<br/>Vercel girişi"] --> WEB
    S["⚙️ hotel_service.py<br/>Uygunluk · ücret · doğrulama"] --> DM["💾 data_manager.py<br/>JSON okuma/yazma"]
    S --> M["📦 models.py<br/>Room · Customer · Reservation"]
    DM --> D[("data/*.json")]
    GUI -.-> V["🎙️ voice_service.py<br/>Konuşmadan metne"]
    WEB -.-> V
```

<details>
<summary><b>📊 Karar süreçlerinin akış şemaları</b></summary>
<br>

| Genel akış | Rezervasyon | Tarih çakışması |
|:---:|:---:|:---:|
| <img src="assets/flows/general.png" width="260"> | <img src="assets/flows/booking.png" width="260"> | <img src="assets/flows/overlap.png" width="260"> |
| **Arama** | **İptal** | **Giriş** |
| <img src="assets/flows/search.png" width="260"> | <img src="assets/flows/cancel.png" width="260"> | <img src="assets/flows/login.png" width="260"> |

</details>

## 🚀 Kurulum

Python **3.10+** ve Tk gereklidir. Ubuntu'da Tk için `python3-tk`, mikrofon için `libportaudio2`, sanal ortam için `python3-venv` gerekebilir.

```bash
git clone https://github.com/taha234/liman-otel-rezervasyon.git
cd liman-otel-rezervasyon

python3 -m venv venv
source venv/bin/activate          # Windows: .\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt

python main.py
```

`main.py` masaüstü penceresini açar ve web sürümünü aynı anda **http://127.0.0.1:5000** adresinde başlatır.

| | |
|---|---|
| 🔑 Yerel yönetici hesabı | `admin` / `admin` |
| 📅 Örnek tarih | `2026-12-13` |
| 🔎 Örnek sorgu kodu | `REZ-2026-0001` |

> [!NOTE]
> Veriler `data/` klasöründeki JSON dosyalarında tutulur. Eş zamanlı kullanım için tek bir `main.py` süreci çalıştırın; arayüzde yenileme veya arama en son kayıtları getirir.

## 🎙️ Sesli giriş

`main.py` ilk açılışta eksik `.env` dosyasını `.env.example`'dan oluşturur. `VOICE_API_KEY` değerini kendi anahtarınızla değiştirip uygulamayı yeniden başlatın.

```env
VOICE_API_KEY=anahtarınız
VOICE_API_URL=https://api.openai.com/v1/audio/transcriptions
VOICE_MODEL=whisper-1
```

- **Gemini** için: `VOICE_API_URL=https://generativelanguage.googleapis.com/v1beta/models`, `VOICE_MODEL=gemini-3.1-flash-lite`
- Anahtar yoksa destekleyen tarayıcılarda Türkçe **Web Speech API** denenir.
- Kayıt sırasında ad ve soyadı **5 saniye** içinde söyleyin; mikrofon izni gerekir.
- PortAudio bulunmayan Linux sistemlerinde FFmpeg ve PulseAudio ile kayıt denenir.

> [!IMPORTANT]
> Ses, kullanılan sağlayıcıya veya tarayıcının tanıma hizmetine iletilebilir. `.env` dosyasını asla depoya eklemeyin.

## ☁️ Web sürümü (Vercel)

Proje kökü doğrudan Vercel'e bağlanabilir; `api/index.py` Flask giriş noktasıdır.

1. Vercel ortam değişkenlerinde `ADMIN_PASSWORD` ve güçlü, rastgele bir `SESSION_SECRET` belirleyin.
2. Ses için isteğe bağlı olarak `VOICE_API_KEY`, `VOICE_API_URL`, `VOICE_MODEL` ekleyin.

> [!WARNING]
> Vercel'de veriler `/tmp/otel` altında örnek başına geçici olarak tutulur. Kalıcı ortak depolama, güçlü kullanıcı doğrulaması ve istek sınırları eklenmeden herkese açık kullanıma uygun değildir. Gerçek müşteri verisi kullanmayın.

## 🧪 Testler

```bash
python -m unittest -v
```

15 birim testi tarih çakışması, ücret ve kapasite hesabı, giriş doğrulama, kalıcılık, oda ve rezervasyon güncelleme, iptal, raporlar (takvim, müşteri listesi, gelir), eş zamanlı rezervasyon, yönetici girişi, web arayüzü ve ses servisini kapsar. Testler her push'ta GitHub Actions ile Python 3.10 ve 3.12 üzerinde çalışır.

## 📁 Proje yapısı

```
.
├── main.py                 # Masaüstü + yerel web sunucusunu başlatır
├── hotel_service.py        # İş kuralları: uygunluk, ücret, doğrulama, istatistik
├── models.py               # Room, Customer, Reservation veri sınıfları
├── data_manager.py         # JSON kalıcılığı
├── voice_service.py        # Konuşmadan metne servis istemcisi
├── web_app.py              # Flask uygulaması
├── desktop_gui/app.py      # Tkinter / ttkbootstrap arayüzü
├── api/index.py            # Vercel giriş noktası
├── templates/ · static/    # Web şablonu, stil ve ses betiği
├── data/                   # rooms.json, reservations.json (örnek veri)
├── assets/                 # Ekran görüntüleri ve akış şemaları
├── test_hotel.py           # Birim testleri
├── PROJE_RAPORU.md/.docx   # Proje raporu
├── SUNUM.pptx              # Proje sunumu (PowerPoint, 6 slayt)
└── SUNUM_VE_KOD_ACIKLAMASI.md
```

## 📚 Dokümantasyon

| Dosya | İçerik |
|---|---|
| [`PROJE_RAPORU.md`](PROJE_RAPORU.md) | Gereksinim analizi, mimari, akış şemaları, test bulguları ve değerlendirme |
| [`PROJE_RAPORU.docx`](PROJE_RAPORU.docx) | Raporun görselleri gömülü Word sürümü |
| [`SUNUM.pptx`](SUNUM.pptx) | 6 slaytlık PowerPoint sunumu; konuşmacı notlarında kimin ne anlatacağı yazılı |
| [`SUNUM_VE_KOD_ACIKLAMASI.md`](SUNUM_VE_KOD_ACIKLAMASI.md) | Görev paylaşımı, kaynak satırları ve olası sorular |

---

<div align="center">
<sub>⚓ Liman · Grup 3 · Taha Demir (171425018) · Halil Şahin (170425002) · Omar Huseynzade (170425906) · 2026</sub>
</div>
