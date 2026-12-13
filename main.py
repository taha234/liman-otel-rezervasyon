import webbrowser
from pathlib import Path
from threading import Thread
from tkinter import messagebox

from werkzeug.serving import make_server

from desktop_gui.app import HotelWindow, url


def main():
    try:
        folder = Path(__file__).resolve().parent
        settings = folder / ".env"
        example = folder / ".env.example"
        if not settings.exists() and example.is_file():
            try:
                with settings.open("x", encoding="utf8") as target:
                    target.write(example.read_text(encoding="utf8"))
            except OSError:
                pass
        from web_app import app, service
        window = HotelWindow(service)
    except (ValueError, OSError) as error:
        messagebox.showerror("Başlatma hatası", f"Veri dosyalarını kontrol edin. {error}")
        return
    try:
        server = make_server("127.0.0.1", 5000, app, threaded=True)
    except (SystemExit, OSError):
        messagebox.showwarning("Web erişimi", "5000 numaralı bağlantı noktası kullanılamıyor.")
    else:
        Thread(target=server.serve_forever, daemon=True).start()
        Thread(target=webbrowser.open, args=(url,), daemon=True).start()
    window.mainloop()


if __name__ == "__main__":
    main()
