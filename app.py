# app.py
import os
import string
import random
from datetime import datetime, timedelta
from io import BytesIO
import base64

from flask import Flask, request, redirect, url_for, render_template, flash, abort, jsonify
import qrcode

import database

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-secret-key")
PORT = int(os.environ.get("PORT", "8000"))

ALPHABET = string.ascii_letters + string.digits

def generate_code(n=6):
    return ''.join(random.choice(ALPHABET) for _ in range(n))

def is_valid_code(code: str):
    return 3 <= len(code) <= 64 and all(c in ALPHABET for c in code)

def create_qr_data(url: str) -> str:
    img = qrcode.make(url)
    buf = BytesIO()
    img.save(buf, format="PNG")
    b64 = base64.b64encode(buf.getvalue()).decode("utf-8")
    return f"data:image/png;base64,{b64}"

def get_base_url() -> str:
    host = request.host_url.rstrip('/')
    return host

@app.before_first_request
def startup():
    # Ensure DB and table exist
    database.init_db()

@app.get("/health")
def health():
    return jsonify(status="ok")

@app.get("/")
def index():
    return render_template("index.html")

@app.post("/shorten")
def shorten():
    long_url = request.form.get("long_url", "").strip()
    custom_code = request.form.get("custom_code", "").strip()
    expire_days = request.form.get("expire_days", "").strip()

    if not long_url:
        flash("Please provide a URL.", "error")
        return redirect(url_for("index"))

    # ensure scheme
    if not (long_url.startswith("http://") or long_url.startswith("https://")):
        long_url = "http://" + long_url

    # expires at
    expires_at = None
    if expire_days:
        try:
            days = int(expire_days)
            if days > 0:
                expires_at = (datetime.utcnow() + timedelta(days=days)).isoformat()
        except ValueError:
            pass

    # determine code
    if custom_code:
        if not is_valid_code(custom_code):
            flash("Custom code must be 3-64 alphanumeric characters.", "error")
            return redirect(url_for("index"))
        if database.is_code_taken(custom_code):
            flash("Custom code already taken.", "error")
            return redirect(url_for("index"))
        code = custom_code
    else:
        code = None
        for _ in range(10):
            candidate = generate_code(6)
            if not database.is_code_taken(candidate):
                code = candidate
                break
        if not code:
            flash("Failed to generate unique code; try again.", "error")
            return redirect(url_for("index"))

    # insert
    database.insert_url(code, long_url, expires_at)
    short_url = f"{get_base_url()}/{code}"
    qr_data_uri = create_qr_data(short_url)
    return render_template("index.html", short_url=short_url, code=code, long_url=long_url, qr_data_uri=qr_data_uri)

@app.get("/stats/<code>")
def stats(code):
    row = database.get_by_code(code)
    if not row:
        abort(404)
    expired = False
    if row["expires_at"]:
        try:
            expired = datetime.fromisoformat(str(row["expires_at"])) < datetime.utcnow()
        except Exception:
            expired = False
    short_url = f"{get_base_url()}/{code}"
    qr_data_uri = create_qr_data(short_url)
    return render_template("stats.html", row=row, short_url=short_url, qr_data_uri=qr_data_uri, expired=expired)

@app.get("/<code>")
def follow(code):
    row = database.get_by_code(code)
    if not row:
        abort(404)
    if row["expires_at"]:
        try:
            if datetime.fromisoformat(str(row["expires_at"])) < datetime.utcnow():
                return render_template("expired.html"), 410
        except Exception:
            pass
    database.increment_clicks(code)
    return redirect(row["long_url"], code=302)

if __name__ == "__main__":
    # development run
    app.run(host="0.0.0.0", port=PORT, debug=True)
