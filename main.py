# SUNUM: webbrowser -> Python'un hazir kutuphanesi. Program acilinca
# SUNUM: web sitesini (http://127.0.0.1:5000) varsayilan tarayicida acmak icin kullanilir.
import webbrowser

# SUNUM: Path -> Dosya ve klasor yollariyla calismayi kolaylastirir.
# SUNUM: Projenin klasorunu bulup data/ klasorundeki JSON dosyalarina ulasmak icin kullanilir.
from pathlib import Path

# ** SUNUM (ONEMLI) ** Thread -> Is parcacigi. Web sunucusunu arka planda calistirir;
# SUNUM: boylece Tkinter penceresi ve web sitesi ayni anda calisir, pencere donmaz.
from threading import Thread

# SUNUM: messagebox -> Tkinter'in hazir uyari pencereleri.
# SUNUM: Veri dosyasi bozuksa veya 5000 portu doluysa kullaniciya hata/uyari gostermek icin.
from tkinter import messagebox

# SUNUM: make_server -> Flask web uygulamasini calistiran kucuk sunucuyu olusturur.
# SUNUM: Flask'in app.run() komutu yerine bu kullanildi cunku arka planda (Thread ile) calistirilabiliyor.
from werkzeug.serving import make_server

# SUNUM: Kendi yazdigimiz masaustu arayuzu modulunden iki sey alinir:
# SUNUM: HotelWindow -> yonetici panelinin ana penceresi (sinif).
# SUNUM: url -> web sitesinin adresi; tarayicida acilacak link.

from desktop_gui.app import HotelWindow, url

# Programın başlangıç noktası: tek servis nesnesi hem masaüstü hem web arayüzüne verilir.
def main():
    try:        # .env yoksa örnek dosyadan oluşturulur.
        folder = Path(__file__).resolve().parent
        settings = folder / ".env"
        example = folder / ".env.example"
        if not settings.exists() and example.is_file():
            try:
                with settings.open("x", encoding="utf8") as target:
                    target.write(example.read_text(encoding="utf8"))
            except OSError:
                pass
        # Web uygulaması ve onun HotelService nesnesi; masaüstü penceresi AYNI nesneyi kullanır.
        # *** Tek servis, iki arayuz. Web sitesinin kullandigi service nesnesi masaustu penceresine de verilir.
        # Iki arayuz ayni veriyi gorur: masaustunde yapilan rezervasyon web'de aninda gorunur.
        from web_app import app, service
        window = HotelWindow(service)
    except (ValueError, OSError) as error:
        messagebox.showerror("Başlatma hatası", f"Veri dosyalarını kontrol edin. {error}")
        return
    try:
        # Web sitesi 5000 numaralı bağlantı noktasında açılır.
        # SUNUM: 127.0.0.1 -> site yalnizca bu bilgisayardan acilir (port 5000).
        server = make_server("127.0.0.1", 5000, app, threaded=True)
    except (SystemExit, OSError):
        messagebox.showwarning("Web erişimi", "5000 numaralı bağlantı noktası kullanılamıyor.")
    else:
        # Sunucu ayrı iş parçacığında çalışır; Tkinter penceresi donmaz.
        # *** Sunucu ayri is parcaciginda (Thread) calisir, Tkinter penceresi donmaz.
        # daemon=True: pencere kapaninca sunucu da kapanir.
        Thread(target=server.serve_forever, daemon=True).start()
        Thread(target=webbrowser.open, args=(url,), daemon=True).start()
    # Tkinter olay döngüsü: pencere kapanınca program (ve web sunucusu) biter.
    # SUNUM: Tkinter olay dongusu: program burada kullanicinin tiklamalarini bekler.
    window.mainloop()


if __name__ == "__main__":
    main()
