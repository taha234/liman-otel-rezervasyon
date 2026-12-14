"""Masaüstü arayüzü (Tkinter + ttkbootstrap).

Düzen: solda kenar çubuğu (menü), sağda üst çubuk ve sayfa içeriği.
Açık / koyu tema: tüm renkler `themes` sözlüğünden gelir; tema değişince sayfa yeniden çizilir.
İş kuralları burada değil, hotel_service.py içindeki HotelService nesnesindedir.
"""
import csv
import tkinter as tk
import tkinter.font as tkfont
import webbrowser
from datetime import date, timedelta
from queue import Queue
from threading import Thread
from tkinter import filedialog, messagebox

import ttkbootstrap as ttk
from PIL import Image, ImageTk
from ttkbootstrap.style import ThemeDefinition

import room_catalog
import voice_service
from hotel_service import authenticate, defaults
from models import active, cancelled, types

url = "http://127.0.0.1:5000"
logo_file = room_catalog.folder / "logo.png"  # static/img/logo.png
font = "Segoe UI"

# ** SUNUM (ONEMLI) ** Acik ve koyu temanin tum renkleri tek sozlukte. Arayuz kodu renk bilmez, sozlukten okur (c['accent'] gibi).
themes = {
    "light": dict(bg="#F7F3EF", side="#FFFFFF", card="#FFFFFF", line="#EADFD6", text="#211A16",
                  muted="#75665C", accent="#A4532E", soft="#F6E7DE", on="#FFFFFF",
                  ok="#2F6B4F", ok_bg="#E3F1E9", off="#9B2C2C", off_bg="#F8E3E3", input="#FFFFFF"),
    "dark": dict(bg="#0F1115", side="#181B22", card="#181B22", line="#2A2F3A", text="#F3F4F6",
                 muted="#A1A6B3", accent="#E39A72", soft="#2A211C", on="#0F1115",
                 ok="#7FC8A0", ok_bg="#1B2A22", off="#F08A8A", off_bg="#2E1C1C", input="#12151B"),
}
c = dict(themes["light"])  # o an geçerli renkler
ui = {"scale": 1.0}  # pencere büyüdükçe yazılar ve boşluklar bu oranla büyür
design = (1200, 800)  # arayüzün tasarlandığı pencere boyutu, piksel (ölçek = 1)


# SUNUM: Olcekleme: tasarim olcusu x pencere olcegi. Pencere buyuyunce yazilar ve bosluklar ayni oranda buyur.
def px(n):
    """Tasarım ölçüsünü o anki pencere boyutuna göre ölçekler."""
    return round(n * ui["scale"]) if n else 0


def f(size, bold=False, family=None):
    """Yazı tipi. Eksi boyut = piksel: ekranın DPI ayarından bağımsız, yalnızca pencereyle büyür."""
    return (family or font, -px(size * 4 / 3), "bold" if bold else "normal")


def scaled(pack):
    """pack() içindeki padx / pady değerlerini ölçekler."""
    return {k: (tuple(px(x) for x in v) if isinstance(v, tuple) else px(v)) if k in ("padx", "pady") else v
            for k, v in pack.items()}

# Yönetici paneli menüsü: (sayfa metodu, başlık).
# SUNUM: Menu bir demet listesi: (metot adi, baslik). Yeni sayfa = listeye bir satir + ayni adli metot.
admin_menu = [("home", "Genel Bakış"), ("daily", "Günlük Özet"), ("calendar", "Doluluk Takvimi"),
              ("booking", "Yeni Rezervasyon"),
              ("bookings", "Rezervasyonlar"), ("customers", "Müşteriler"), ("rooms", "Oda Yönetimi"),
              ("revenue", "Gelir ve İstatistik")]
room_fields = dict(number="Oda no", kind="Oda tipi", capacity="Kapasite", price="Gecelik (TL)")
people = dict(first="Ad", last="Soyad", phone="Telefon")


def cash(amount):
    return f"{int(amount):,}".replace(",", ".") + " TL"


months = "Oca Şub Mar Nis May Haz Tem Ağu Eyl Eki Kas Ara".split()
weekdays = "Pzt Sal Çar Per Cum Cmt Paz".split()


def short(amount):
    """Grafik etiketleri için kısa tutar: 21.000 → 21 bin, 1.250.000 → 1,3 mn."""
    if amount >= 1_000_000:
        return f"{amount / 1_000_000:.1f} mn".replace(".", ",")
    return f"{amount / 1000:.1f}".rstrip("0").rstrip(".").replace(".", ",") + " bin" if amount >= 1000 else str(amount)


def turkish(day_text):
    year, month, day_ = str(day_text).split("-")
    return f"{int(day_)} {months[int(month) - 1]} {year}"


# SUNUM: Kucuk yapi taslari (label, frame, card, button ...): her sayfa bunlarla kurulur, kod tekrari olmaz.
# ---------- Küçük yapı taşları: her sayfa bunlarla kurulur ----------

def label(parent, text, size=11, color="text", bold=False, bg=None, **pack):
    widget = tk.Label(parent, autostyle=False, text=text, fg=c[color], bg=bg or parent["background"],
                      font=f(size, bold), justify="left", anchor="w")
    widget.pack(**scaled({"anchor": "w", **pack}))
    return widget


def frame(parent, color=None, **pack):
    widget = tk.Frame(parent, autostyle=False, bg=c[color] if color else parent["background"])
    widget.pack(**scaled({"fill": "x", **pack}))
    return widget


def card(parent, pad=20, **pack):
    """Kenarlıklı beyaz (koyu temada koyu gri) kutu."""
    outer = tk.Frame(parent, autostyle=False, bg=c["card"], highlightthickness=1,
                     highlightbackground=c["line"], padx=px(pad), pady=px(pad))
    outer.pack(**scaled({"fill": "x", "pady": (0, 16), **pack}))
    return outer


def button(parent, text, action, style="primary", side="left"):
    widget = ttk.Button(parent, text=text, command=action, bootstyle=style, padding=(px(14), px(8)), cursor="hand2")
    widget.pack(side=side, padx=(0, px(8)), pady=px(4))
    return widget


def chip(parent, text, good=True, side="left"):
    return label(parent, f"  {text}  ", 9, "ok" if good else "off", True,
                 bg=c["ok_bg" if good else "off_bg"], side=side, anchor="n")


def upper(text):
    return text.replace("i", "İ").replace("ı", "I").upper()  # Türkçe büyük harf: giriş -> GİRİŞ


# SUNUM: Etiketli giris kutulari. Tarih alanina takvim (DateEntry), oda tipine acilir liste gelir.
# Degerler StringVar sozlugu olarak doner.
def fields(parent, labels, initial=None, width=16, new_row=True):
    """Etiketli giriş kutuları oluşturur; değerleri StringVar sözlüğü olarak döndürür."""
    values = {}
    row = frame(parent, pady=(0, 6)) if new_row else parent
    for key, title in labels.items():
        block = frame(row, side="left", padx=(0, 12), fill="none", anchor="n")
        label(block, upper(title), 8, "muted", True, pady=(0, 3))
        var = tk.StringVar(value=str((initial or {}).get(key, "") or ""))
        if key in ("start", "end", "date"):
            control = ttk.DateEntry(block, dateformat="%Y-%m-%d", firstweekday=0, width=12,
                                    startdate=date.fromisoformat(var.get() or str(date.today())))
            control.entry.configure(textvariable=var)
        elif key == "kind":
            control = ttk.Combobox(block, values=types, state="readonly", textvariable=var, width=width - 2)
        else:
            control = ttk.Entry(block, textvariable=var, width=6 if key in ("guests", "capacity") else width,
                                show="•" if key == "password" else "")
        control.pack(anchor="w")
        values[key] = var
    return values


def read(values):
    return {key: var.get().strip() for key, var in values.items()}


def table(parent, headings, height=8, widths=None):
    holder = frame(parent, fill="both", expand=True, pady=(8, 8))
    tree = ttk.Treeview(holder, columns=list(range(len(headings))), show="headings",
                        height=height, selectmode="browse")
    scroll = ttk.Scrollbar(holder, command=tree.yview, bootstyle="round")
    tree.configure(yscrollcommand=scroll.set)
    scroll.pack(side="right", fill="y")
    tree.pack(fill="both", expand=True)
    for i, title in enumerate(headings):
        # SUNUM: Basliga tiklayinca sort calisir. i=i: her baslik KENDI sutun numarasini hatirlasin (lambda tuzagi).
        tree.heading(i, text=title, anchor="w", command=lambda i=i: sort(tree, i))
        tree.column(i, width=px((widths or {}).get(title, 120)), minwidth=px(50), anchor="w")
    tree.tag_configure("alt", background=c["bg"])
    return tree


# ** SUNUM (ONEMLI) ** Metin olarak siralasaydik '9' > '10' cikardi. '25.500 TL' -> 25500 sayisina cevrilir.
# (0, sayi) ve (1, metin) demetleri sayilarla yazilari karistirmadan siralar.
def sort_key(text):
    """Sayılar sayı gibi (9 < 10), tutarlar TL'siz, yazılar Türkçe harf farkı gözetmeden sıralanır."""
    digits = text.replace(" TL", "").replace(".", "")
    return (0, int(digits), "") if digits.isdigit() else (1, 0, text.casefold())


def sort(tree, column):
    """Başlığa tıklayınca o sütuna göre sıralar; ikinci tıklama sırayı ters çevirir (▲ / ▼)."""
    # SUNUM: Ayni sutun zaten artan siradaysa ikinci tiklama sirayi ters cevirir.
    reverse = getattr(tree, "sorted_by", None) == (column, False)
    rows = sorted(tree.get_children(), key=lambda k: sort_key(tree.set(k, column)), reverse=reverse)
    for index, key in enumerate(rows):
        # SUNUM: Satirlar yeni siraya tasinir, zebra (alt) renkleri yeniden verilir.
        tree.move(key, "", index)
        tree.item(key, tags=("alt",) if index % 2 else ())
    for i in range(len(tree["columns"])):
        text = tree.heading(i, "text").rstrip(" ▲▼")
        tree.heading(i, text=text + ((" ▼" if reverse else " ▲") if i == column else ""))
    tree.sorted_by = (column, reverse)


# SUNUM: Excel'e aktar: tabloda ne gorunuyorsa (filtre ve siralama dahil) CSV dosyasina yazilir.
def export(tree, title):
    """Tablodaki satırları Excel'in doğrudan açabileceği CSV dosyasına yazar (Türkçe karakterli)."""
    rows = [tree.item(k, "values") for k in tree.get_children()]
    if not rows:
        raise ValueError("Dışa aktarılacak kayıt yok.")
    path = filedialog.asksaveasfilename(title="Excel'e aktar", defaultextension=".csv",
                                        initialfile=f"{title}-{date.today()}.csv",
                                        filetypes=[("CSV (Excel)", "*.csv")])
    if not path:
        return
    # ** SUNUM (ONEMLI) ** utf-8-sig: bastaki BOM isareti sayesinde Excel Turkce karakterleri bozmadan acar.
    # ';' ayirici: Turkce Excel ondalikta virgul kullandigi icin sutunlar noktali virgulle ayrilir.
    with open(path, "w", newline="", encoding="utf-8-sig") as file:  # BOM: Excel Türkçe karakterleri doğru okur
        writer = csv.writer(file, delimiter=";")  # Türkçe Excel noktalı virgül bekler
        writer.writerow(tree.heading(i, "text").rstrip(" ▲▼") for i in range(len(tree["columns"])))
        writer.writerows(rows)
    messagebox.showinfo("Dışa aktarıldı", f"{len(rows)} satır kaydedildi:\n{path}")


# ** SUNUM (ONEMLI) ** Grafik icin hazir kutuphane (matplotlib) kullanilmadi.
# Tkinter Canvas'ina dikdortgen ve yazi cizilerek grafik uretilir; ek kurulum gerekmez.
def bar_chart(parent, items, height=220):
    """Basit sütun grafiği (Canvas): items = [(etiket, tutar), ...]. Pencere boyutuna göre yeniden çizilir."""
    canvas = tk.Canvas(parent, autostyle=False, bg=parent["background"], highlightthickness=0, height=px(height))
    canvas.pack(fill="both", expand=True, pady=(px(8), 0))

    def draw(event=None):
        canvas.delete("all")
        w, h = canvas.winfo_width(), canvas.winfo_height()
        # SUNUM: Veri yoksa mesaj yazilir; bos listede max() hata verirdi.
        if not items:
            canvas.create_text(w / 2, h / 2, text="Henüz gelir yok", fill=c["muted"], font=f(10))
            return
        top, bottom = px(24), px(26)
        peak = max(v for _, v in items) or 1
        slot = w / len(items)
        bar = min(px(56), slot * 0.6)
        canvas.create_line(0, h - bottom, w, h - bottom, fill=c["line"])
        for i, (name, value) in enumerate(items):
            x = slot * i + slot / 2
            # ** SUNUM (ONEMLI) ** ORANTI: sutun yuksekligi = cizim alani x deger / en buyuk deger.
            # Canvas'ta y asagi dogru artar, bu yuzden alttan cikarilir.
            y = h - bottom - (h - top - bottom) * value / peak
            canvas.create_rectangle(x - bar / 2, y, x + bar / 2, h - bottom, fill=c["accent"], width=0)
            canvas.create_text(x, y - px(9), text=short(value), fill=c["text"], font=f(9, True))
            canvas.create_text(x, h - bottom / 2, text=name, fill=c["muted"], font=f(9))

    # SUNUM: Pencere boyutu degisince (<Configure> olayi) grafik yeniden cizilir.
    canvas.bind("<Configure>", draw)
    return canvas


def populate(tree, rows):
    tree.delete(*tree.get_children())
    for index, row in enumerate(rows):
        tree.insert("", "end", values=row, tags=("alt",) if index % 2 else ())


def selected(tree):
    if not tree.selection():
        raise ValueError("Önce tablodan bir satır seçin.")
    return tree.item(tree.selection()[0], "values")[0]


def clickable(widget, action):
    """Bir kutuyu ve içindeki her şeyi tıklanabilir yapar (oda kartları için)."""
    widget.bind("<Button-1>", lambda e: action())
    widget.configure(cursor="hand2")
    for child in widget.winfo_children():
        clickable(child, action)


# ---------- Ana pencere ----------

# SUNUM: Ana pencere sinifi: ttk.Window'dan KALITIM alir.
class HotelWindow(ttk.Window):
    def __init__(self, service):
        super().__init__(title="Liman Hotel | Otel Rezervasyon Sistemi")
        self.service = service
        # SUNUM: Yonetici girisi yapildi mi? Yetki kontrolu bu degiskene bakar.
        self.admin = False  # yönetici girişi yapıldı mı
        # ** SUNUM (ONEMLI) ** Masaustu personel icindir: program dogrudan yonetici girisiyle acilir. Musteriler web sitesini kullanir.
        self.view = ("login", ())  # uygulama yönetici girişiyle açılır
        for name, colors in themes.items():  # iki temayı ttkbootstrap'e tanıt
            # SUNUM: Iki tema ttkbootstrap'e tanitilir (dugme, tablo ve giris kutulari icin).
            self.style.register_theme(ThemeDefinition(f"liman_{name}", themetype=name, colors=dict(
                primary=colors["accent"], secondary=colors["muted"], success=colors["ok"],
                info=colors["accent"], warning="#C98A1B", danger=colors["off"], light=colors["soft"],
                dark=colors["text"], bg=colors["card"], fg=colors["text"], selectbg=colors["accent"],
                selectfg=colors["on"], border=colors["line"], inputfg=colors["text"],
                inputbg=colors["input"], active=colors["soft"])))
        self.theme_file = service.data.folder / "tema.txt"
        # SUNUM: Secilen tema tema.txt dosyasinda saklanir; program tekrar acilinca hatirlanir.
        self.theme = self.theme_file.read_text().strip() if self.theme_file.exists() else "light"
        self.theme = self.theme if self.theme in themes else "light"
        self.iconphoto(True, ImageTk.PhotoImage(Image.open(logo_file).resize((64, 64), Image.LANCZOS)))
        self.geometry("1280x820")
        self.minsize(1000, 640)
        self.state("zoomed")  # tam ekran (ekranı kaplayan pencere) açılır
        self.resize_job = None
        self.bind("<Configure>", self.on_resize)
        self.apply_theme()

    # ** SUNUM (ONEMLI) ** Olcek = pencere boyutu / tasarim boyutu (1200x800).
    # Sayfa yalnizca olcek degisince, surukleme bittikten 150 ms sonra bir kez yeniden cizilir.
    def on_resize(self, event):
        """Pencere boyutu değişince ölçeği yeniden hesaplar; değiştiyse sayfayı yeniden çizer."""
        if event.widget is not self:
            return
        scale = min(event.width / design[0], event.height / design[1])
        scale = round(max(0.8, min(3.0, scale)) * 20) / 20  # 0,05'lik adımlar
        if scale != ui["scale"]:
            ui["scale"] = scale
            if self.resize_job:
                self.after_cancel(self.resize_job)
            self.resize_job = self.after(150, self.apply_theme)

    # ** SUNUM (ONEMLI) ** Arayuzdeki tum hatalar burada yakalanir ve mesaj kutusunda gosterilir. Program hicbir hatada kapanmaz.
    def report_callback_exception(self, kind, error, trace):
        messagebox.showerror("İşlem yapılamadı", str(error) if isinstance(error, ValueError)
                             else "İşlem tamamlanamadı. Dosya ve cihaz ayarlarını kontrol edin.")

    def apply_theme(self):
        c.update(themes[self.theme])
        self.style.theme_use(f"liman_{self.theme}")
        for name, size in (("TkDefaultFont", 10), ("TkTextFont", 10), ("TkHeadingFont", 9), ("TkMenuFont", 10)):
            tkfont.nametofont(name).configure(family=font, size=-px(size * 4 / 3))  # ttk düğme / giriş yazıları
        self.option_add("*TCombobox*Listbox.font", f(10))
        self.style.configure("Treeview", rowheight=px(34), font=f(10))
        self.style.configure("Treeview", background=c["card"], fieldbackground=c["card"], foreground=c["text"],
                             bordercolor=c["line"], lightcolor=c["line"], darkcolor=c["line"])
        self.style.configure("Treeview.Heading", font=f(9, True), background=c["bg"],
                             foreground=c["muted"], relief="flat", bordercolor=c["line"])
        self.style.map("Treeview.Heading", background=[("active", c["soft"])])
        self.style.map("TCombobox", fieldbackground=[("readonly", c["input"])],
                       foreground=[("readonly", c["text"])], selectbackground=[("readonly", c["input"])],
                       selectforeground=[("readonly", c["text"])])
        self.configure(bg=c["bg"])
        self.show(*self.view)

    # SUNUM: Tema degisir, dosyaya yazilir, sayfa yeniden cizilir.
    def toggle_theme(self):
        self.theme = "dark" if self.theme == "light" else "light"
        try:
            self.theme_file.write_text(self.theme)
        except OSError:
            pass
        self.apply_theme()

    # ** SUNUM (ONEMLI) ** Tek gezinti fonksiyonu: yeni pencere acilmaz, Frame'ler degisir.
    # Once yetki kontrolu, sonra getattr(self, name)(*args) ile sayfa cizilir.
    # args ile sayfaya bilgi tasinir (or. takvimden gelen rezervasyon kodu).
    def show(self, name, args=()):
        """Kabuğu (kenar çubuğu + üst çubuk) kurar, ardından istenen sayfayı çizer."""
        # Yetki: giriş yapılmadan yalnızca giriş sayfası açılır
        # ** SUNUM (ONEMLI) ** YETKI: giris yapilmadan yalnizca giris sayfasi acilir. |= kume birlesimiyle izinli sayfalar eklenir.
        # Izinsiz bir sayfa istenirse giris sayfasina yonlendirilir.
        allowed = {"login"}
        if self.admin:
            allowed |= {key for key, _ in admin_menu} | {"confirm"}
        if name not in allowed:  # izinsiz sayfa: panele ya da giriş sayfasına yönlendir
            name, args = ("home" if self.admin else "login"), ()
        self.view = (name, args)
        # SUNUM: Her sayfa degisiminde Enter kisayolu sifirlanir; bir sayfanin kisayolu digerine tasinmaz.
        self.unbind("<Return>")  # önceki sayfanın Enter kısayolu taşınmasın
        if hasattr(self, "shell"):
            self.shell.destroy()
        self.shell = frame(self, "bg", fill="both", expand=True)
        self.sidebar(name)
        main = frame(self.shell, "bg", side="left", fill="both", expand=True)
        titles = {**dict(admin_menu), "login": "",
                  "confirm": "Rezervasyon Özeti"}
        top = frame(main, "bg", padx=32, pady=(24, 8))
        label(top, titles.get(name, ""), 20, bold=True, side="left")
        if self.admin:
            chip(top, "YÖNETİCİ", side="left").pack_configure(padx=px(12), pady=px(9))
        label(top, turkish(date.today()), 10, "muted", side="right", pady=10)
        self.body = frame(main, "bg", fill="both", expand=True, padx=32, pady=(8, 24))
        # SUNUM: Metodu adiyla bul ve cagir: 'daily' -> self.daily().
        getattr(self, name)(*args)

    # SUNUM: Sol menu: secili sayfa vurgulanir. Giris yapilmadiysa menu bos kalir.
    def sidebar(self, current):
        side = tk.Frame(self.shell, autostyle=False, bg=c["side"], width=px(250),
                        highlightthickness=1, highlightbackground=c["line"])
        side.pack(side="left", fill="y")
        side.pack_propagate(False)
        brand = tk.Frame(side, autostyle=False, bg=c["side"])
        brand.pack(pady=(px(30), px(30)))
        size = px(46)
        self.logo = ImageTk.PhotoImage(Image.open(logo_file).resize((size, size), Image.LANCZOS))
        tk.Label(brand, autostyle=False, image=self.logo, bg=c["side"]).pack(side="left")
        spaced = "\u2009".join("LİMAN HOTEL").replace("\u2009 \u2009", "  ")  # harf arası boşluk
        tk.Label(brand, autostyle=False, text=spaced, bg=c["side"], fg=c["text"],
                 font=f(12, True)).pack(side="left", padx=(px(10), 0))

        def item(key, title):
            on = key == current
            row = tk.Frame(side, autostyle=False, bg=c["soft"] if on else c["side"])
            row.pack(fill="x", padx=px(14), pady=px(2))
            tk.Frame(row, autostyle=False, width=px(4), bg=c["accent"] if on else c["side"]).pack(side="left", fill="y")
            tk.Label(row, autostyle=False, text=title, bg=row["background"], fg=c["text"] if on else c["muted"],
                     font=f(11, on), padx=px(14), pady=px(9), anchor="w").pack(fill="x")
            clickable(row, lambda: self.show(key))

        for key, title in admin_menu if self.admin else []:
            item(key, title)
        bottom = tk.Frame(side, autostyle=False, bg=c["side"])
        bottom.pack(side="bottom", fill="x", padx=px(14), pady=px(18))
        mode = "☀  Açık tema" if self.theme == "dark" else "☾  Koyu tema"
        ttk.Button(bottom, text=mode, command=self.toggle_theme, bootstyle="secondary-outline",
                   cursor="hand2").pack(fill="x", pady=px(3))
        ttk.Button(bottom, text="Web sitesini aç", command=lambda: webbrowser.open(url),
                   bootstyle="secondary-outline", cursor="hand2").pack(fill="x", pady=px(3))
        if self.admin:
            ttk.Button(bottom, text="Çıkış yap", command=self.logout, bootstyle="danger-outline",
                       cursor="hand2").pack(fill="x", pady=px(3))

    # ---------- Yönetici sayfaları ----------

    # SUNUM: Genel Bakis: bugunun doluluk kartlari ve oda kartlari. Karta tiklayinca o oda icin rezervasyon formu acilir.
    def home(self):
        label(self.body, "Hoş geldiniz", 24, bold=True)
        label(self.body, "Bugünün durumu aşağıda. Bir odaya tıklayarak o oda için rezervasyon açabilirsiniz.",
              11, "muted", pady=(0, 18))
        today = self.service.stats(str(date.today()))
        moves = self.service.movements(str(date.today()))
        row = frame(self.body, pady=(0, 18))
        for title, value in (("Bugün boş oda", today["free"]), ("Bugün dolu oda", today["full"]),
                             ("Doluluk", f"%{today['occupancy']:g}"), ("Bugün giriş", len(moves["arrivals"])),
                             ("Bugün çıkış", len(moves["departures"]))):
            box = card(row, 16, side="left", expand=True, padx=(0, 12), pady=0)
            label(box, title, 10, "muted")
            label(box, value, 22, "accent", True)
        label(self.body, "Odalarımız", 15, bold=True, pady=(0, 8))
        grid = frame(self.body, fill="both", expand=True)
        for i, room in enumerate(self.service.rooms()):
            info = room_catalog.info(room)
            box = tk.Frame(grid, autostyle=False, bg=c["card"], highlightthickness=1,
                           highlightbackground=c["line"], padx=px(18), pady=px(14))
            box.grid(row=i // 3, column=i % 3, sticky="nsew", padx=(0, px(12)), pady=(0, px(12)))
            grid.columnconfigure(i % 3, weight=1, uniform="room")
            grid.rowconfigure(i // 3, weight=1)  # kartlar boş alanı doldurur
            top = frame(box)
            label(top, room.number, 26, "accent", True, side="left")
            chip(top, "Bugün dolu" if room.number in today["present"] else "Bugün boş",
                 room.number not in today["present"], side="right")
            label(box, info["name"], 13, bold=True)
            label(box, f"{room.kind} · {room.capacity} kişi", 10, "muted")
            label(box, f"{cash(room.price)} / gece", 11, "text", True, pady=(6, 0))
            clickable(box, lambda n=room.number: self.show("booking", (dict(number=n),)))

    # SUNUM: Yeni rezervasyon: 1) tarih + kisi ile uygun odalari ara, 2) misafir bilgileri, 3) ozet.
    def booking(self, initial=None):
        initial = {**defaults(), **(initial or {})}
        box = card(self.body, fill="both", expand=True)
        label(box, "1 · Tarih ve kişi sayısı", 13, bold=True, pady=(0, 8))
        row = frame(box)
        values = fields(row, dict(start="Giriş", end="Çıkış", guests="Kişi"), initial, new_row=False)
        kind = tk.StringVar(value="Tümü")
        block = frame(row, side="left", fill="none", anchor="n")
        label(block, "ODA TİPİ", 8, "muted", True, pady=(0, 3))
        ttk.Combobox(block, values=("Tümü", *types), textvariable=kind, width=13, state="readonly").pack()
        actions = frame(box)
        info = label(box, "", 10, "accent", True)
        tree = table(box, ["Oda", "Oda adı", "Tip", "Kapasite", "Gecelik", "Toplam"], 5,
                     dict(Oda=70, Kapasite=80))

        def refresh(by_date=True):
            room_type = "" if kind.get() == "Tümü" else kind.get()
            criteria = read({k: values[k] for k in ("start", "end", "guests")})
            # SUNUM: Uygun odalari servis hesaplar; arayuz yalnizca tabloya yazar.
            found = self.service.rooms(room_type, **(criteria if by_date else {}))
            nights = (date.fromisoformat(criteria["end"]) - date.fromisoformat(criteria["start"])).days
            populate(tree, [(r.number, room_catalog.info(r)["name"], r.kind, f"{r.capacity} kişi",
                             cash(r.price), cash(r.price * nights) if by_date else "—") for r in found])
            info.config(text=f"{len(found)} uygun oda · {nights} gece" if by_date else f"{len(found)} oda")

        button(actions, "Uygun odaları ara", refresh)
        button(actions, "Tüm odalar", lambda: refresh(False), "secondary-outline")

        box = card(self.body)
        label(box, "2 · Misafir bilgileri", 13, bold=True, pady=(0, 8))
        values.update(fields(box, dict(number="Oda no", **people), initial))
        tree.bind("<<TreeviewSelect>>", lambda e: values["number"].set(selected(tree)) if tree.selection() else None)
        row = frame(box)
        self.mic(row, values)
        button(row, "Özeti gör  →", lambda: self.show("confirm", (read(values),)))
        refresh()

    # ** SUNUM (ONEMLI) ** Once preview=True ile KAYDETMEDEN ozet; Onayla'ya basinca expected fiyatla kayit.
    # Web ile AYNI reserve fonksiyonu.
    def confirm(self, data, code=None):
        item = self.service.reserve(**data, code=code, preview=True)  # kaydetmeden hesaplar
        box = card(self.body, 28)
        label(box, "Bilgileri kontrol edin", 18, bold=True, pady=(0, 10))
        self.summary(box, item)
        label(box, "Onay verdiğinizde rezervasyon kaydedilir.", 10, "muted", pady=(10, 6))
        row = frame(box)
        back = ("bookings", ()) if code else ("booking", (data,))

        def commit():
            saved = self.service.reserve(**data, code=code, expected=item.price)
            messagebox.showinfo("Kaydedildi", f"Rezervasyon numaranız: {saved.code}")
            self.show("bookings")

        button(row, "Onayla", commit, "success")
        button(row, "Geri dön", lambda: self.show(*back), "secondary-outline")

    def summary(self, parent, item):
        grid = frame(parent)
        facts = [("Misafir", item.customer.name), ("Telefon", item.customer.phone),
                 ("Oda", f"{room_catalog.info(item)['name']} · {item.number}"),
                 ("Tip / kişi", f"{item.kind} · {item.guests} kişi"),
                 ("Giriş", turkish(item.start)), ("Çıkış", turkish(item.end))]
        for i, (title, value) in enumerate(facts):
            cell = tk.Frame(grid, autostyle=False, bg=c["bg"], padx=px(12), pady=px(8))
            cell.grid(row=i // 2, column=i % 2, sticky="nsew", padx=(0, px(8)), pady=(0, px(8)))
            grid.columnconfigure(i % 2, weight=1)
            label(cell, title, 9, "muted")
            label(cell, value, 11, bold=True)
        bill = frame(parent, pady=(6, 0))
        label(bill, f"{item.nights} gece × {cash(item.price)}", 12, "muted", side="left")
        label(bill, cash(item.total), 20, "accent", True, side="right")

    # ** SUNUM (ONEMLI) ** Ses kaydi ayri is parcaciginda (Thread) alinir, arayuz donmaz.
    # Sonuc Queue ile aktarilir; finish() 150 ms'de bir sonucu kontrol eder.
    def mic(self, parent, values):
        """Mikrofondan 5 sn kayıt alır, yapay zekâ ile ad-soyada çevirir (arka planda)."""
        def record():
            if not voice_service.configured():
                messagebox.showinfo("Sesli giriş", ".env dosyasına VOICE_API_KEY ekleyip uygulamayı yeniden başlatın.")
                return
            result = Queue()
            control.configure(text="🎙  Dinliyor… 5 sn", state="disabled")

            def worker():  # arayüz donmasın diye ayrı iş parçacığında
                try:
                    result.put(voice_service.listen())
                except Exception:
                    result.put(None)

            def finish():
                if result.empty():
                    control.after(150, finish)
                    return
                control.configure(text="🎙  Adı sesle gir", state="normal")
                words = (result.get() or "").split()
                if not words:
                    raise ValueError("Ses alınamadı. Mikrofon ve hizmet ayarlarını denetleyin.")
                values["first"].set(" ".join(words[:-1]) or words[0])
                values["last"].set(words[-1] if len(words) > 1 else "")

            Thread(target=worker, daemon=True).start()
            finish()

        control = button(parent, "🎙  Adı sesle gir", record, "secondary-outline")

    # ---------- Giriş ----------

    def login(self):
        box = card(self.body, 40, fill="none", anchor="center", expand=True, pady=(0, 80))
        label(box, "YÖNETİCİ PANELİ", 9, "accent", True)
        label(box, "Personel girişi", 22, bold=True)
        label(box, "Otel yönetimine devam etmek için oturum açın.", 10, "muted", pady=(0, 16))
        self.credentials = fields(box, dict(username="Kullanıcı adı"), width=30)
        self.credentials.update(fields(box, dict(password="Şifre"), width=30))
        row = frame(box, pady=(6, 0))
        button(row, "Giriş yap  →", self.sign_in)
        self.bind("<Return>", lambda e: self.sign_in())  # Enter ile giriş

    # SUNUM: Sifre authenticate ile kontrol edilir (web ile ayni fonksiyon). Yanlissa ValueError -> mesaj kutusu.
    def sign_in(self):
        if not authenticate(**read(self.credentials)):
            raise ValueError("Kullanıcı adı veya şifre hatalı.")
        self.admin = True
        self.unbind("<Return>")
        self.show("home")

    # SUNUM: admin = False -> yetki kontrolu artik hicbir panel sayfasini actirmaz.
    def logout(self):
        """Yönetici çıkışı: giriş ekranına döner."""
        self.admin = False
        self.show("login")

    # SUNUM: Gunluk Ozet: secilen gunun dolulugu, oda durumlari ve resepsiyon (giris / cikis) listesi.
    def daily(self):
        """Seçilen günün doluluğu, oda durumları ve resepsiyon (giriş / çıkış) listesi."""
        head = frame(self.body)
        date_field = fields(head, dict(date="Tarih"), dict(date=defaults()["start"]), new_row=False)["date"]
        area = frame(self.body, fill="both", expand=True)

        def refresh():
            selected = date_field.get()
            # SUNUM: Iki servis cagrisi: stats (doluluk) ve movements (giris / cikis).
            stats, moves = self.service.stats(selected), self.service.movements(selected)
            for child in area.winfo_children():
                child.destroy()
            row = frame(area, pady=(8, 8))
            for title, value in (("Toplam oda", stats["total"]), ("Dolu", stats["full"]), ("Boş", stats["free"]),
                                 ("Doluluk", f"%{stats['occupancy']:g}"), ("Giriş", len(moves["arrivals"])),
                                 ("Çıkış", len(moves["departures"]))):
                box = card(row, 14, side="left", expand=True, padx=(0, 10), pady=0)
                label(box, title, 10, "muted")
                label(box, value, 20, "accent", True)
            row = frame(area, fill="both", expand=True)
            box = card(row, side="left", fill="both", expand=True, padx=(0, 16))
            label(box, "Odaların durumu", 13, bold=True)
            tree = table(box, ["Oda", "Oda adı", "Durum", "Konaklayan"], 6, dict(Oda=60))
            names = stats["present"]
            populate(tree, [(r.number, room_catalog.info(r)["name"], "Dolu" if r.number in names else "Boş",
                             names.get(r.number, "—")) for r in self.service.rooms()])
            box = card(row, side="left", fill="both", expand=True)
            label(box, "Resepsiyon listesi", 13, bold=True)
            label(box, "Çift tıklayınca rezervasyon açılır.", 9, "muted")
            tree = table(box, ["Hareket", "Kod", "Müşteri", "Oda", "Telefon"], 6, dict(Hareket=80, Oda=60))
            # SUNUM: Girisler ve cikislar iki liste ureteciyle tek tabloda birlestirilir (+).
            populate(tree, [("Giriş", b.code, b.customer.name, b.number, b.customer.phone) for b in moves["arrivals"]]
                     + [("Çıkış", b.code, b.customer.name, b.number, b.customer.phone) for b in moves["departures"]])
            # SUNUM: Cift tiklama -> show('bookings', (kod,)) o rezervasyonu acar.
            tree.bind("<Double-1>", lambda e: tree.selection() and
                      self.show("bookings", (tree.item(tree.selection()[0], "values")[1],)))

        button(head, "Göster", refresh).pack_configure(anchor="s", pady=(0, px(6)))
        button(head, "Bugün", lambda: (date_field.set(str(date.today())), refresh()),
               "secondary-outline").pack_configure(anchor="s", pady=(0, px(6)))
        refresh()

    # ** SUNUM (ONEMLI) ** DOLULUK TAKVIMI: satirlar odalar, sutunlar 14 gece. Veri servisten gelir, burada yalnizca cizilir.
    def calendar(self, first=None):
        """Doluluk takvimi: satırlar odalar, sütunlar 14 gece. Dolu hücre rezervasyonu,
        boş hücre o oda ve o gece için yeni rezervasyonu açar."""
        first = date.fromisoformat(first) if first else date.today()
        nights, grid = self.service.calendar(first, 14)
        head = frame(self.body, pady=(0, 8))
        # SUNUM: Onceki / sonraki hafta: +-7 gun, takvim yeni baslangic tarihiyle yeniden acilir.
        move = lambda days: self.show("calendar", (str(first + timedelta(days=days)),))
        button(head, "←  Önceki hafta", lambda: move(-7), "secondary-outline")
        button(head, "Bugün", lambda: self.show("calendar"), "secondary-outline")
        button(head, "Sonraki hafta  →", lambda: move(7), "secondary-outline")
        label(head, f"{turkish(nights[0])} – {turkish(nights[-1])}", 12, bold=True, side="left", padx=(12, 0), pady=(10, 0))
        label(head, "Dolu hücre: rezervasyonu aç · Boş hücre: yeni rezervasyon", 9, "muted", side="right", pady=(12, 0))
        box = card(self.body, 16, fill="both", expand=True)
        canvas = tk.Canvas(box, autostyle=False, bg=c["card"], highlightthickness=0)
        canvas.pack(fill="both", expand=True)

        def draw(event=None):
            canvas.delete("all")
            w, h = canvas.winfo_width(), canvas.winfo_height()
            left, top = px(170), px(46)
            # SUNUM: Hucre genisligi = kalan genislik / 14. Satir yuksekligi pencereye gore -> takvim her ekrana sigar.
            cw = (w - left) / len(nights)
            rh = min(px(58), (h - top) / max(1, len(grid)))
            for i, night in enumerate(nights):
                d, x = date.fromisoformat(night), left + i * cw
                # SUNUM: weekday(): 5 = Cumartesi, 6 = Pazar -> hafta sonu sutunlari renkli.
                if d.weekday() >= 5:  # hafta sonu sütunu hafif renkli
                    canvas.create_rectangle(x, 0, x + cw, top + rh * len(grid), fill=c["bg"], width=0)
                color = c["accent"] if d == date.today() else c["muted"]
                canvas.create_text(x + cw / 2, px(12), text=weekdays[d.weekday()], fill=color, font=f(8, True))
                canvas.create_text(x + cw / 2, px(31), text=f"{d.day} {months[d.month - 1]}" if d.day == 1 or i == 0
                                   else d.day, fill=color, font=f(10, True))
            for r, (room, cells) in enumerate(grid):
                y = top + r * rh
                canvas.create_line(0, y, w, y, fill=c["line"])
                canvas.create_text(px(4), y + rh / 2 - px(8), text=room.number, anchor="w", fill=c["text"], font=f(12, True))
                canvas.create_text(px(4), y + rh / 2 + px(10), text=room_catalog.info(room)["name"][:20], anchor="w",
                                   fill=c["muted"], font=f(8))
                i = 0
                # ** SUNUM (ONEMLI) ** Ardisik gece birlestirme: ayni rezervasyonun ('is' -> ayni nesne) art arda gelen geceleri
                # tek bir cubuk olarak cizilir. Bos geceler tek tek hucre olur.
                while i < len(cells):
                    item, j = cells[i], i
                    while j < len(cells) and cells[j] is item and (item or j == i):
                        j += 1  # aynı rezervasyonun ardışık gecelerini tek çubukta birleştir
                    x1, x2 = left + i * cw + px(2), left + j * cw - px(2)
                    # SUNUM: Her cubuga / hucreye bir etiket (tag) verilir; tiklama olayi bu etikete baglanir.
                    tag = f"cell{r}_{i}"
                    if item:
                        canvas.create_rectangle(x1, y + px(6), x2, y + rh - px(6), fill=c["accent"], width=0, tags=tag)
                        # SUNUM: Musteri adi cubuga sigmazsa Font.measure ile piksel genisligi olculur ve ... ile kisaltilir.
                        text, room_ = item.customer.name, tkfont.Font(font=f(9, True))
                        while text and room_.measure(text) > x2 - x1 - px(14):  # çubuğa sığana kadar kısalt
                            text = text[:-2] + "…" if len(text) > 2 else ""
                        canvas.create_text(x1 + px(8), y + rh / 2, text=text, anchor="w", fill=c["on"],
                                           font=f(9, True), tags=tag)
                        # SUNUM: Dolu cubuga tiklama -> Rezervasyonlar sayfasi o kodla acilir.
                        # code=item.code: lambda'ya o anki deger sabitlenir (yoksa hepsi son rezervasyonu acardi).
                        canvas.tag_bind(tag, "<Button-1>", lambda e, code=item.code: self.show("bookings", (code,)))
                    else:
                        start = date.fromisoformat(nights[i])
                        canvas.create_rectangle(x1, y + px(6), x2, y + rh - px(6), fill="", outline=c["line"],
                                                dash=(2, 3), tags=tag)
                        # SUNUM: Bos hucreye tiklama -> o oda ve o gece doldurulmus yeni rezervasyon formu.
                        canvas.tag_bind(tag, "<Button-1>", lambda e, n=room.number, s=start: self.show(
                            "booking", (dict(number=n, start=str(s), end=str(s + timedelta(days=1)), guests="1"),)))
                    canvas.tag_bind(tag, "<Enter>", lambda e: canvas.configure(cursor="hand2"))
                    canvas.tag_bind(tag, "<Leave>", lambda e: canvas.configure(cursor=""))
                    i = j
            # SUNUM: Bugun gorunen araliktaysa bugunu gosteren dikey cizgi cizilir.
            x = left + nights.index(str(date.today())) * cw if str(date.today()) in nights else None
            if x is not None:  # bugünü gösteren dikey çizgi
                canvas.create_line(x, top - px(4), x, top + rh * len(grid), fill=c["accent"], width=px(2))

        canvas.bind("<Configure>", draw)

    # SUNUM: Gelir ve Istatistik: ozet kartlar + aylik gelir ve oda tipine gore gelir grafikleri.
    def revenue(self):
        """Gelir raporu: özet kartlar, aylık gelir ve oda tipine göre gelir grafikleri."""
        stats, report = self.service.stats(defaults()["start"]), self.service.revenue_report()
        row = frame(self.body, pady=(0, 16))
        best = f"Oda {report['best']}" if report["best"] else "—"
        for title, value in (("Toplam gelir", cash(stats["revenue"])), ("Aktif rezervasyon", stats["active"]),
                             ("İptal", stats["cancelled"]), ("Müşteri", stats["customers"]),
                             # SUNUM: :g bicimi gereksiz sifirlari atar (3.0 -> 3); nokta virgule cevrilir -> Turkce ondalik.
                             ("Ort. konaklama", f"{report['average']:g} gece".replace(".", ",")),
                             ("En çok kazandıran", best)):
            box = card(row, 14, side="left", expand=True, padx=(0, 10), pady=0)
            label(box, title, 10, "muted")
            label(box, value, 18, "accent", True)
        row = frame(self.body, fill="both", expand=True)
        box = card(row, side="left", fill="both", expand=True, padx=(0, 16))
        label(box, "Aylık gelir", 13, bold=True)
        label(box, "Rezervasyonun başladığı aya göre; iptaller hariç.", 9, "muted")
        # SUNUM: '2026-12' -> 'Ara 26'. [-8:] -> yalnizca son 8 ay, grafik kalabaliklasmaz.
        # Ayni bar_chart fonksiyonu iki grafikte de kullanilir -> kod tekrari yok.
        bar_chart(box, [(f"{months[int(m[5:]) - 1]} {m[2:4]}", v) for m, v in list(report["months"].items())[-8:]])
        box = card(row, side="left", fill="both", expand=True)
        label(box, "Oda tipine göre gelir", 13, bold=True)
        label(box, "Hangi oda tipi daha çok kazandırıyor?", 9, "muted")
        bar_chart(box, list(report["kinds"].items()))

    # SUNUM: Oda yonetimi: ekle / guncelle / sil. Kurallar serviste: ayni numara iki kez eklenemez,
    # aktif rezervasyonlu oda silinemez, kapasite mevcut rezervasyonun altina dusurulemez.
    def rooms(self):
        box = card(self.body, fill="both", expand=True)
        label(box, "Oda envanteri", 13, bold=True)
        tree = table(box, ["Oda", "Oda adı", "Tip", "Kapasite", "Gecelik"], 6, dict(Oda=70))
        populate(tree, [(r.number, room_catalog.info(r)["name"], r.kind, r.capacity, r.price)
                        for r in self.service.rooms()])
        values = fields(box, room_fields, dict(kind=types[0]))

        def fill(event):
            if tree.selection():
                number, _, kind, capacity, price = tree.item(tree.selection()[0], "values")
                for key, value in zip(values, (number, kind, capacity, price)):
                    values[key].set(value)

        def save(action):
            data = read(values)
            if action != "add" and selected(tree) != data["number"]:
                raise ValueError("İşlem yapılacak odayı seçin. Oda numarası sabittir.")
            if action == "delete":
                if not messagebox.askyesno("Silme", "Seçilen oda silinsin mi?"):
                    return
                self.service.delete_room(data["number"])
            else:
                self.service.save_room(**data, update=action == "edit")
            self.show("rooms")

        tree.bind("<<TreeviewSelect>>", fill)
        row = frame(box)
        button(row, "Oda ekle", lambda: save("add"), "success")
        button(row, "Güncelle", lambda: save("edit"))
        button(row, "Sil", lambda: save("delete"), "danger-outline")

    # SUNUM: Rezervasyonlar: arama, durum filtresi, siralama, Excel'e aktarma, guncelleme ve iptal.
    # query parametresi: takvim, gunluk ozet ve musteriler sayfasi buraya arama metni gonderir.
    def bookings(self, query=""):
        """Rezervasyon listesi: arama, durum filtresi, sıralama, Excel'e aktarma ve düzenleme."""
        box = card(self.body, fill="both", expand=True)
        row = frame(box)
        search = fields(row, dict(query="Ad, telefon, oda veya kod"), dict(query=query), width=30, new_row=False)["query"]
        status = tk.StringVar(value="Tümü")
        block = frame(row, side="left", fill="none", anchor="n", padx=(0, 12))
        label(block, "DURUM", 8, "muted", True, pady=(0, 3))
        ttk.Combobox(block, values=("Tümü", active, cancelled), textvariable=status, width=13,
                     state="readonly").pack()
        tree = table(box, ["Kod", "Müşteri", "Telefon", "Oda", "Giriş", "Çıkış", "Kişi", "Toplam", "Durum"],
                     8, dict(Oda=60, Kişi=50))
        tree.tag_configure("off", foreground=c["muted"])
        count = label(box, "", 9, "muted")

        def refresh(*_):
            found = [b for b in self.service.search(search.get())
                     # SUNUM: Filtre: 'Tumu' seciliyse hepsi, degilse durumu eslesenler.
                     if status.get() == "Tümü" or b.status == status.get()]
            populate(tree, [(b.code, b.customer.name, b.customer.phone, b.number, b.start, b.end,
                             b.guests, cash(b.total), b.status) for b in found])
            # SUNUM: Iptal edilen satirlara 'off' etiketi verilir -> gri yazi.
            for key in tree.get_children():  # iptal edilenler soluk görünür
                if tree.set(key, 8) != active:
                    tree.item(key, tags=tree.item(key, "tags") + ("off",))
            total = sum(b.total for b in found if b.status == active)
            count.config(text=f"{len(found)} kayıt · aktiflerin toplamı {cash(total)}")
            # SUNUM: Tek sonuc varsa (or. takvimden gelindi) satir otomatik secilir ve form dolar.
            if len(found) == 1:  # tek sonuç (ör. takvimden gelindi): seç ve forma doldur
                tree.selection_set(tree.get_children()[0])

        # SUNUM: trace_add: filtre degisir degismez liste yenilenir, ayrica 'Ara'ya basmak gerekmez.
        status.trace_add("write", refresh)
        button(row, "Ara", refresh).pack_configure(anchor="s", pady=(0, px(6)))
        button(row, "Excel'e aktar", lambda: export(tree, "rezervasyonlar"),
               "secondary-outline").pack_configure(anchor="s", pady=(0, px(6)))
        self.bind("<Return>", refresh)  # arama kutusunda Enter ile ara

        box = card(self.body)
        label(box, "Seçili rezervasyon", 13, bold=True, pady=(0, 8))
        values = fields(box, dict(number="Oda no", start="Giriş", end="Çıkış", guests="Kişi"), defaults())
        values.update(fields(box, people))

        def fill(event):
            if tree.selection():
                item = self.service.get(selected(tree))
                # SUNUM: {**a, **b}: rezervasyon ve musteri sozlukleri birlestirilip forma doldurulur.
                data = {**item.to_dict(), **item.customer.to_dict()}
                for key in values:
                    values[key].set(data[key])

        def cancel():
            code = selected(tree)
            # SUNUM: Iptal oncesi onay sorulur. Iptal kaydi silmez, durumu degistirir.
            if messagebox.askyesno(code, "Rezervasyon iptal edilsin mi?"):
                self.service.cancel(code)
                refresh()

        tree.bind("<<TreeviewSelect>>", fill)
        row = frame(box)
        button(row, "Yeni kayıt", lambda: self.show("confirm", (read(values),)), "success")
        button(row, "Güncelle", lambda: self.show("confirm", (read(values), selected(tree))))
        button(row, "İptal et", cancel, "danger-outline")
        refresh()

    # SUNUM: Musteriler: telefon numarasina gore gruplanmis liste, en cok harcayan ustte.
    def customers(self):
        """Müşteri listesi: telefon numarasına göre gruplanmış, harcamaya göre sıralı."""
        box = card(self.body, fill="both", expand=True)
        row = frame(box)
        query = fields(row, dict(query="Ad veya telefon"), width=30, new_row=False)["query"]
        tree = table(box, ["Müşteri", "Telefon", "Rezervasyon", "Aktif", "Toplam gece", "Harcama", "Son konaklama"],
                     12, dict(Aktif=70))
        info = label(box, "", 9, "muted")

        def refresh(*_):
            # SUNUM: Gruplama serviste (customer_list) yapilir; arayuz yalnizca tabloya yazar.
            people_ = self.service.customer_list(query.get())
            populate(tree, [(p["name"], p["phone"], p["count"], p["active"], p["nights"], cash(p["spent"]),
                             turkish(p["last"]) if p["last"] else "—") for p in people_])
            # SUNUM: Tekrar gelen musteri = birden fazla rezervasyonu olan. sum(1 for ...) uretec ifadesi.
            loyal = sum(1 for p in people_ if p["count"] > 1)
            info.config(text=f"{len(people_)} müşteri · {loyal} tekrar gelen · "
                             "Çift tıklayınca müşterinin rezervasyonları açılır.")

        button(row, "Ara", refresh).pack_configure(anchor="s", pady=(0, px(6)))
        button(row, "Excel'e aktar", lambda: export(tree, "musteriler"),
               "secondary-outline").pack_configure(anchor="s", pady=(0, px(6)))
        self.bind("<Return>", refresh)
        # SUNUM: Cift tiklama -> telefon numarasiyla Rezervasyonlar sayfasi acilir.
        tree.bind("<Double-1>", lambda e: tree.selection() and
                  self.show("bookings", (tree.item(tree.selection()[0], "values")[1],)))
        refresh()
