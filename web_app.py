import os
import secrets

from flask import Flask, flash, jsonify, redirect, render_template, request, session
from werkzeug.exceptions import HTTPException

import room_catalog
import voice_service
from hotel_service import HotelService, authenticate, defaults, find, stay
from models import active, types

app = Flask(__name__)
# SUNUM: SECRET_KEY oturum cerezini imzalar. SAMESITE: baska siteden gelen istekte cerez gonderilmez.
app.config.update(SECRET_KEY=os.getenv("SESSION_SECRET") or secrets.token_hex(32),
                  MAX_CONTENT_LENGTH=6 * 1024 * 1024, SESSION_COOKIE_SAMESITE="Lax",
                  SESSION_COOKIE_SECURE=bool(os.getenv("VERCEL")))
# SUNUM: Web'in servis nesnesi. main.py ayni nesneyi masaustu penceresine de verir.
service = HotelService()
months = "Oca Şub Mar Nis May Haz Tem Ağu Eyl Eki Kas Ara".split()


# SUNUM: Sablon filtresi: {{ 21000|tl }} -> 21.000 TL
@app.template_filter("tl")
def money(amount):
    """21000 -> '21.000 TL' (Türkçe binlik ayırıcı)."""
    return f"{int(amount):,}".replace(",", ".") + " TL"


@app.template_filter("tarih")
def turkish_date(value):
    """'2026-12-14' -> '14 Ara 2026'."""
    year, month, day_ = str(value).split("-")
    return f"{int(day_)} {months[int(month) - 1]} {year}"


# ** SUNUM (ONEMLI) ** Her istekten once calisir. /admin oturum acmadan acilmaz.
# Her POST isteginde CSRF jetonu kontrol edilir: baska bir site kullanici adina form gonderemez.
@app.before_request
def protect():
    if request.path.startswith("/admin") and not session.get("admin"):
        return redirect("/login")
    if request.method == "POST":
        if request.path == "/api/transcribe" and not voice_service.configured():
            return jsonify(fallback=True, language="tr-TR")
        token = request.headers.get("X-CSRF-Token") or request.form.get("token")
        if not token or token != session.get("token"):
            raise ValueError("Oturum süresi doldu. Sayfayı yenileyin.")


# SUNUM: Hata olunca kullanicinin hangi sayfaya donecegine burasi karar verir.
def back_to():
    """Hata olunca kullanıcının döneceği sayfa: formu gönderdiği sayfanın kendisi."""
    form = request.form
    if request.path == "/book":
        number = form.get("number", "")
        return f"/oda/{number}" if number.isdigit() else "/#odalar"
    if request.path.startswith("/admin"):
        return "/admin#form" if request.path == "/admin/book" else "/admin"
    if request.path == "/query":
        return "/admin" if session.get("admin") and "/admin" in (request.referrer or "") else "/#sorgula"
    return {"/login": "/login", "/cancel": "/"}.get(request.path, "/#odalar")


# ** SUNUM (ONEMLI) ** Hata olunca ayri bir hata sayfasi acilmaz: uyari ayni sayfanin ustunde cikar,
# kullanicinin yazdiklari silinmez (sifre haric).
@app.errorhandler(Exception)
def failure(error):
    message = str(error) if isinstance(error, ValueError) else "İşlem tamamlanamadı."
    status = error.code if isinstance(error, HTTPException) else 400
    if request.path.startswith("/api/"):
        return jsonify(error=message), status
    target = back_to()
    if request.method == "GET" and target.split("#")[0] == request.path and not request.args:
        return page("error", message=message), status  # aynı sayfaya dönmek döngü yaratırdı
    # Ayrı bir hata sayfası yerine: uyarıyı göster, aynı sayfaya dön, yazılanları koru
    flash(message, "error")
    if request.path in ("/book", "/admin/book", "/login"):  # şifre hariç yazılanları sakla
        session["form"] = {k: v for k, v in request.form.items() if k not in ("token", "password", "expected")}
    elif request.path == "/":  # hatalı arama: seçilen tarihler kutularda kalsın
        session["form"] = request.args.to_dict()
    return redirect(target)


def remembered():
    """Hata sonrası formda yazılı olanlar (bir kez okunur)."""
    return session.pop("form", {})


# SUNUM: Her sayfanin kendi sablonu var (templates/home.html, room.html ...), hepsi base.html'i genisletir.
def page(view, **context):
    # Her görünümün kendi şablonu var: templates/<view>.html (hepsi base.html'i genişletir)
    return render_template(f"{view}.html", view=view, types=types, active=active,
                           info=room_catalog.info, credits=room_catalog.credits(),
                           token=session.setdefault("token", secrets.token_hex(24)),
                           voice=voice_service.configured(), **context)


# SUNUM: Ana sayfa. Tarih secildiyse service.rooms(...) yalnizca UYGUN odalari dondurur.
@app.get("/")
def home():
    values = {**defaults(), **request.args.to_dict(), **remembered()}
    searched = "start" in request.args
    filters = {key: values[key] for key in defaults()} if searched else {}
    rooms = service.rooms(values.get("kind", ""), **filters)
    nights = stay(values["start"], values["end"], values["guests"])[0] if searched else None
    return page("home", rooms=rooms, values=values, searched=searched, nights=nights)


# SUNUM: /oda/301 -> oda detay sayfasi. <int:number>: adres sayi degilse sayfa bulunamaz (404).
@app.get("/oda/<int:number>")
def room_page(number):
    room = find(service.rooms(), number)
    values = {**defaults(), **request.args.to_dict(), **remembered(), "number": number}
    return page("room", room=room, values=values)


# ** SUNUM (ONEMLI) ** Iki adimli onay: ilk gonderimde preview=True ile ozet, ikinci gonderimde expected fiyatla kayit.
# Masaustuyle AYNI reserve fonksiyonu.
@app.post("/book")
@app.post("/admin/book")
def book():
    admin = request.path.startswith("/admin")
    code = (request.form.get("code") or None) if admin else None
    data = {k: request.form.get(k, "") for k in "number start end guests first last phone".split()}
    if "expected" not in request.form:
        item = service.reserve(**data, code=code, preview=True)
        return page("preview", data=data, item=item, code=code)
    item = service.reserve(**data, code=code, expected=request.form["expected"])
    flash(f"Kaydedildi • {item.code}")
    return redirect("/admin") if admin else page("detail", item=item)


@app.post("/query")
def query():
    return page("detail", item=service.get(request.form.get("code")))


@app.post("/cancel")
def cancel():
    code = request.form.get("code")
    service.cancel(code)
    flash("Rezervasyon iptal edildi.")
    return page("detail", item=service.get(code))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        if not authenticate(request.form.get("username"), request.form.get("password")):
            raise ValueError("Kullanıcı adı veya şifre hatalı.")
        session.clear()
        # SUNUM: Giristen once oturum temizlenir (eski oturum tasinmaz), sonra yonetici olarak isaretlenir.
        session["admin"] = True
        return redirect("/admin")
    return page("login", values=remembered())


@app.post("/logout")
def logout():
    session.clear()
    return redirect("/")


@app.get("/admin")
def dashboard():
    selected = request.args.get("date", defaults()["start"])
    query_text = request.args.get("q", "")
    item = service.get(request.args["edit"]) if "edit" in request.args else None
    values = {**item.to_dict(), **item.customer.to_dict()} if item else defaults()
    values = {**values, **remembered()}
    return page("admin", stats=service.stats(selected), rooms=service.rooms(), values=values,
                bookings=service.search(query_text), selected=selected, query=query_text)


@app.post("/admin/room")
def room():
    action = request.form["action"]
    if action == "delete":
        service.delete_room(request.form["number"])
    elif action in ("add", "update"):
        service.save_room(*(request.form[k] for k in ("number", "kind", "capacity", "price")),
                          update=action == "update")
    else:
        raise ValueError("Geçersiz işlem.")
    flash("Oda listesi güncellendi.")
    return redirect("/admin")


# SUNUM: Tarayicidan gelen ses kaydi yapay zekaya gonderilir, ad-soyad metni JSON olarak doner.
@app.post("/api/transcribe")
def transcribe():
    file = request.files.get("audio")
    if not file:
        raise ValueError("Ses kaydı bulunamadı.")
    name = "ses.mp4" if file.mimetype == "audio/mp4" else "ses.webm"
    return jsonify(text=voice_service.transcribe(file.read(), name))
