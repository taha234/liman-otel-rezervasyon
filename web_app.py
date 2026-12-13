import os
import secrets

from flask import Flask, flash, jsonify, redirect, render_template, request, session
from werkzeug.exceptions import HTTPException

import voice_service
from hotel_service import HotelService, authenticate, defaults
from models import active, types

app = Flask(__name__)
app.config.update(SECRET_KEY=os.getenv("SESSION_SECRET") or secrets.token_hex(32),
                  MAX_CONTENT_LENGTH=6 * 1024 * 1024, SESSION_COOKIE_SAMESITE="Lax",
                  SESSION_COOKIE_SECURE=bool(os.getenv("VERCEL")))
service = HotelService()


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


@app.errorhandler(Exception)
def failure(error):
    message = str(error) if isinstance(error, ValueError) else "İşlem tamamlanamadı."
    status = error.code if isinstance(error, HTTPException) else 400
    if request.path.startswith("/api/"):
        return jsonify(error=message), status
    return page("error", message=message), status


def page(view, **context):
    return render_template("hotel.html", view=view, types=types, active=active,
                           token=session.setdefault("token", secrets.token_hex(24)),
                           voice=voice_service.configured(), **context)


@app.get("/")
def home():
    values = {**defaults(), **request.args.to_dict()}
    filters = {key: values[key] for key in defaults()} if "start" in request.args else {}
    return page("home", rooms=service.rooms(values.get("kind", ""), **filters), values=values)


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
        session["admin"] = True
        return redirect("/admin")
    return page("login")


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


@app.post("/api/transcribe")
def transcribe():
    file = request.files.get("audio")
    if not file:
        raise ValueError("Ses kaydı bulunamadı.")
    name = "ses.mp4" if file.mimetype == "audio/mp4" else "ses.webm"
    return jsonify(text=voice_service.transcribe(file.read(), name))
