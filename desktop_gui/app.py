import tkinter as tk
import webbrowser
from queue import Queue
from threading import Thread
from tkinter import messagebox

import ttkbootstrap as ttk
from PIL import Image, ImageDraw, ImageTk

import voice_service
from hotel_service import authenticate, defaults
from models import active, types

navy, teal, gray = "#142d43", "#08796f", "#63798a"
paper = "#eff5f6"
url = "http://127.0.0.1:5000"
room_fields = dict(number="Oda no", kind="Oda tipi", capacity="Kapasite", price="Gecelik (TL)")
dates = dict(start="Giriş • YYYY-AA-GG", end="Çıkış • YYYY-AA-GG", guests="Kişi")
people = dict(first="Ad", last="Soyad", phone="Telefon")
booking_fields = dict(number="Oda no", **dates, **people)
metrics = dict(total="Toplam oda", full="Dolu", free="Boş", occupancy="Doluluk",
               count="Rezervasyon", active="Aktif", cancelled="İptal", customers="Müşteri",
               revenue="Toplam gelir")


def cash(amount):
    return f"{amount:,}".replace(",", ".") + " TL"


def label(parent, text, size=11, color=navy, bold=False, **options):
    widget = tk.Label(parent, autostyle=False, text=text, fg=color, bg=parent["background"],
                      font=("Arial", size, "bold" if bold else "normal"), **options)
    widget.pack(anchor="w", pady=3)
    return widget


def box(parent, side="top", pad=0, color="white", **options):
    frame = tk.Frame(parent, autostyle=False, bg=color, padx=pad, pady=pad)
    frame.pack(side=side, **options)
    return frame


def button(parent, text, action, style="primary", side="left"):
    widget = ttk.Button(parent, text=text, command=action, bootstyle=style, padding=(13, 9))
    widget.pack(side=side, padx=4, pady=6)
    return widget


def fields(parent, labels, initial=None, vertical=False):
    values = {}
    for key, title in labels.items():
        block = box(parent, "top" if vertical else "left", color=parent["background"], padx=4)
        label(block, title, 10, gray)
        var = tk.StringVar(value=(initial or {}).get(key, ""))
        if key == "kind":
            control = ttk.Combobox(block, values=types, state="readonly", textvariable=var, width=15)
        else:
            width = 30 if vertical else (8 if key in ("number", "guests") else 14)
            control = ttk.Entry(block, textvariable=var, width=width,
                                show="*" if key == "password" else "")
        control.pack(pady=(0, 5))
        values[key] = var
    return values


def read(values):
    return {key: var.get().strip() for key, var in values.items()}


def table(parent, headings, height=10):
    frame = box(parent, fill="both", expand=True, pady=7)
    tree = ttk.Treeview(frame, columns=list(range(len(headings))), show="headings",
                        height=height, selectmode="browse")
    scroll = ttk.Scrollbar(frame, command=tree.yview)
    tree.configure(yscrollcommand=scroll.set)
    scroll.pack(side="right", fill="y")
    tree.pack(fill="both", expand=True)
    for i, title in enumerate(headings):
        tree.heading(i, text=title, anchor="w")
        tree.column(i, width=62 if title in ("Oda", "Kişi") else 135, minwidth=40)
    tree.tag_configure("alt", background="#f0f7f7")
    return tree


def populate(tree, rows):
    tree.delete(*tree.get_children())
    for index, row in enumerate(rows):
        tree.insert("", "end", values=row, tags=("alt",) if index % 2 else ())


def selected(tree):
    if not tree.selection():
        raise ValueError("Önce tablodan bir satır seçin.")
    return tree.item(tree.selection()[0], "values")[0]


def summary(item):
    return (f"{item.customer.name}   •   {item.customer.phone}\n\n"
            f"Oda {item.number}   /   {item.kind}   /   {item.guests} kişi\n"
            f"{item.start}   →   {item.end}\n\n"
            f"{item.nights} gece   ×   {cash(item.price)}   =   {cash(item.total)}\n"
            f"Durum   •   {item.status}")


class HotelWindow(ttk.Window):
    def __init__(self, service):
        super().__init__(themename="flatly", title="Liman | Mini Otel Rezervasyon Sistemi")
        self.service = service
        self.tk.call("tk", "scaling", min(1.38, float(self.tk.call("tk", "scaling"))))
        self.geometry("1160x760")
        self.minsize(1060, 650)
        self.style.configure("Treeview", rowheight=30, font=("Arial", 11))
        self.style.configure("Treeview.Heading", font=("Arial", 10, "bold"), foreground=teal)
        self.style.configure("TNotebook.Tab", padding=(16, 10))
        self.home()

    def report_callback_exception(self, kind, error, trace):
        messagebox.showerror("İşlem yapılamadı", str(error) if isinstance(error, ValueError)
                             else "İşlem tamamlanamadı. Dosya ve cihaz ayarlarını kontrol edin.")

    def page(self, title, admin=False):
        if hasattr(self, "page_frame"):
            self.page_frame.destroy()
        self.page_frame = box(self, color=paper, fill="both", expand=True)
        header = box(self.page_frame, pad=16, color=navy, fill="x")
        if title:
            button(header, "Çıkış yap" if admin else "Ana sayfa", self.home, "light", "right")
        label(header, "  LIMAN    /    " + (title or "Otel Rezervasyon Sistemi"), 15, "white", True)
        return box(self.page_frame, pad=22, color=paper, fill="both", expand=True)

    def home(self):
        self.admin = False
        body = self.page("")
        card = box(body, pad=42, pady=76)
        label(card, "L I M A N     /     B U T İ K   O T E L", 11, teal, True)
        label(card, "Hoş geldiniz", 32, bold=True)
        label(card, "Konaklamanızı planlayın veya mevcut rezervasyonunuzu yönetin.", 12, gray)
        row = box(card, pady=22, fill="x")
        button(row, "Müşteri Paneli   →", self.customer_panel, "success")
        button(row, "Yönetici Girişi", self.login)
        button(card, "Web Sürümünü Aç", lambda: webbrowser.open(url), "primary-outline")

    def login(self):
        body = self.page("Yönetici girişi")
        card = box(body, pad=36, pady=55)
        label(card, "Personel erişimi", 22, bold=True)
        label(card, "Devam etmek için oturum açın.", 11, gray)
        self.credentials = fields(card, dict(username="Kullanıcı adı", password="Şifre"), vertical=True)
        button(card, "Giriş yap   →", self.sign_in)

    def sign_in(self):
        if not authenticate(**read(self.credentials)):
            raise ValueError("Kullanıcı adı veya şifre hatalı.")
        self.admin = True
        self.dashboard()

    def customer_panel(self, initial=None):
        body = self.page("Müşteri paneli")
        label(body, "Konaklamanızı planlayın", 21, bold=True)
        area = box(body, pad=14, fill="both", expand=True)
        row = box(area, fill="x")
        values = fields(row, dates, initial or defaults())
        criteria = values.copy()
        kind = tk.StringVar(value="Tümü")
        ttk.Combobox(row, values=("Tümü", *types), textvariable=kind,
                     width=14, state="readonly").pack(side="left", padx=6)

        def refresh(filter_dates):
            room_type = "" if kind.get() == "Tümü" else kind.get()
            found = self.service.rooms(room_type, **(read(criteria) if filter_dates else {}))
            populate(tree, [tuple(r.to_dict().values()) for r in found])
            info.config(text=f"{len(found)} oda   /   " + ("Tarihe uygun" if filter_dates else "Oda listesi"))

        button(row, "Uygun oda ara", lambda: refresh(True), "success")
        button(row, "Listele", lambda: refresh(False), "primary-outline")
        info = label(area, "", 10, teal, True)
        tree = table(area, room_fields.values(), 6)
        self.customer_values = values
        row = box(area, fill="x")
        values.update(fields(row, dict(number="Oda no", **people), initial))
        tree.bind("<<TreeviewSelect>>", lambda e: values["number"].set(selected(tree)) if tree.selection() else None)
        self.mic(row, values)
        button(row, "Özeti gör   →", lambda: self.confirm(read(values)), "success")
        lookup = box(body, pad=8, fill="x", pady=(10, 0))
        code = fields(lookup, dict(code="Rezervasyon no"))
        button(lookup, "Sorgula / İptal", lambda: self.details(code["code"].get()))
        refresh(False)
        self.room_tree = tree

    def mic(self, parent, values):
        def record():
            if not voice_service.configured():
                messagebox.showinfo("Sesli giriş", ".env dosyasında VOICE_API_KEY= sonrasına anahtarınızı yapıştırın ve uygulamayı yeniden başlatın.")
                return
            result = Queue()
            control.configure(text="Dinliyor • 5 sn", state="disabled")

            def worker():
                try:
                    result.put(voice_service.listen())
                except Exception:
                    result.put(None)

            def finish():
                if result.empty():
                    control.after(150, finish)
                    return
                control.configure(text="Sesle ad gir", state="normal")
                words = (result.get() or "").split()
                if not words:
                    raise ValueError("Ses alınamadı. Mikrofon ve hizmet ayarlarını denetleyin.")
                values["first"].set(" ".join(words[:-1]) or words[0])
                values["last"].set(words[-1] if len(words) > 1 else "")

            Thread(target=worker, daemon=True).start()
            finish()

        control = button(parent, "Sesle ad gir", record, "light")
        icon = Image.new("RGBA", (20, 20))
        pen = ImageDraw.Draw(icon)
        pen.rounded_rectangle((7, 1, 13, 12), 3, fill=teal)
        pen.arc((4, 3, 16, 15), 0, 180, fill=teal, width=2)
        pen.line((10, 15, 10, 18), fill=teal, width=2)
        pen.line((6, 18, 14, 18), fill=teal, width=2)
        control.icon = ImageTk.PhotoImage(icon)
        control.configure(image=control.icon, compound="left")

    def confirm(self, data, code=None):
        item = self.service.reserve(**data, code=code, preview=True)
        body = self.page("Rezervasyon özeti", self.admin)
        card = box(body, pad=36, pady=45)
        label(card, "Bilgileri kontrol edin", 22, bold=True)
        label(card, summary(item).rsplit("Durum", 1)[0].strip(), 14, justify="left")
        label(card, "Onay verdiğinizde rezervasyon kaydedilir.", 11, gray)

        def commit():
            saved = self.service.reserve(**data, code=code, expected=item.price)
            messagebox.showinfo("Kaydedildi", f"Rezervasyon numarası: {saved.code}")
            self.dashboard(2) if self.admin else self.customer_panel()

        button(card, "Onayla", commit, "success")
        button(card, "Geri dön", lambda: self.dashboard(2) if self.admin else self.customer_panel(data),
               "primary-outline")

    def details(self, code):
        item = self.service.get(code)
        if item.status == active:
            if messagebox.askyesno(item.code, summary(item) + "\n\nRezervasyonu iptal etmek istiyor musunuz?"):
                self.service.cancel(item.code)
                messagebox.showinfo("Başarılı", "Rezervasyon iptal edildi.")
                if self.admin:
                    self.dashboard(2)
        else:
            messagebox.showinfo(item.code, summary(item))

    def dashboard(self, index=0):
        if not self.admin:
            return self.login()
        body = self.page("Yönetici paneli", True)
        self.tabs = ttk.Notebook(body)
        self.tabs.pack(fill="both", expand=True)
        for title in ("Günlük özet", "Oda yönetimi", "Rezervasyonlar", "Müşteriler", "Gelir ve istatistik"):
            self.tabs.add(tk.Frame(self.tabs, bg="white", padx=16, pady=14), text=title)
        self.tabs.select(index)
        self.tabs.bind("<<NotebookTabChanged>>", self.draw_tab)
        self.draw_tab()

    def draw_tab(self, event=None):
        if not self.admin or not self.tabs.winfo_exists():
            return
        index = self.tabs.index("current")
        frame = self.nametowidget(self.tabs.select())
        for child in frame.winfo_children():
            child.destroy()
        if index == 1:
            self.room_editor(frame)
        elif index in (2, 3):
            self.booking_editor(frame, index == 2)
        else:
            self.overview(frame, index == 0)

    def overview(self, frame, daily):
        header = box(frame, fill="x")
        area = box(frame, fill="both", expand=True)
        if daily:
            date_field = fields(header, dict(start="Tarih • YYYY-AA-GG"), defaults())["start"]
        else:
            label(header, "Tüm dönemler", 21, bold=True)

        def refresh():
            stats = self.service.stats(date_field.get() if daily else defaults()["start"])
            for child in area.winfo_children():
                child.destroy()
            row = box(area, fill="x", pady=10)
            for key in list(metrics)[:4] if daily else list(metrics)[4:]:
                card = box(row, "left", pad=14, color=paper, expand=True, fill="x", padx=4)
                label(card, metrics[key], 11, gray)
                value = stats[key]
                if key == "occupancy":
                    value = f"%{value:g}".replace(".", ",")
                label(card, cash(value) if key == "revenue" else value, 19, teal, True)
            if daily:
                tree = table(area, ["Oda", "Oda tipi", "Durum", "Konaklayan"], 6)
                names = stats["present"]
                populate(tree, [(r.number, r.kind, "Dolu" if r.number in names else "Boş",
                                 names.get(r.number, "—")) for r in self.service.rooms()])
            else:
                label(area, "İptal edilenler gelir ve müşteri sayısına katılmaz.", 11, gray)
                tree = table(area, ["Rezervasyon", "Oda tipi", "Gece", "Gelir"], 6)
                populate(tree, [(b.code, b.kind, b.nights, cash(b.total))
                                for b in self.service.search() if b.status == active])

        button(header, "Yenile", refresh, "primary", "right")
        refresh()

    def room_editor(self, frame):
        label(frame, "Oda envanteri", 19, bold=True)
        tree = table(frame, room_fields.values(), 7)
        populate(tree, [tuple(r.to_dict().values()) for r in self.service.rooms()])
        values = fields(box(frame, fill="x"), room_fields, dict(kind=types[0]))

        def fill(event):
            if tree.selection():
                for key, value in zip(values, tree.item(tree.selection()[0], "values")):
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
            messagebox.showinfo("Başarılı", "Oda listesi güncellendi.")
            self.draw_tab()

        tree.bind("<<TreeviewSelect>>", fill)
        row = box(frame, fill="x")
        button(row, "Oda ekle", lambda: save("add"), "success")
        button(row, "Güncelle", lambda: save("edit"))
        button(row, "Sil", lambda: save("delete"), "danger-outline")
        button(row, "Yenile", self.draw_tab, "primary-outline", "right")

    def booking_editor(self, frame, editable):
        row = box(frame, fill="x")
        query = fields(row, dict(query="Ad, telefon, oda veya rezervasyon no"))["query"]
        tree = table(frame, ["Rezervasyon", "Müşteri", "Telefon", "Oda", "Giriş", "Çıkış",
                             "Kişi", "Toplam", "Durum"], 5)

        def refresh():
            populate(tree, [(b.code, b.customer.name, b.customer.phone, b.number, b.start,
                             b.end, b.guests, cash(b.total), b.status)
                            for b in self.service.search(query.get())])

        button(row, "Ara / Yenile", refresh)
        refresh()
        if not editable:
            return
        values = fields(box(frame, fill="x"), booking_fields, defaults())

        def fill(event):
            if tree.selection():
                item = self.service.get(selected(tree))
                data = {**item.to_dict(), **item.customer.to_dict()}
                for key in values:
                    values[key].set(data[key])

        tree.bind("<<TreeviewSelect>>", fill)
        row = box(frame, fill="x")
        button(row, "Yeni kayıt", lambda: self.confirm(read(values)), "success")
        button(row, "Güncelle", lambda: self.confirm(read(values), selected(tree)))
        button(row, "Ayrıntı / İptal", lambda: self.details(selected(tree)), "danger-outline")
