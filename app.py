from flask import Flask, request, redirect, abort, render_template, send_file
import validators
import string
import random
from flask_sqlalchemy import SQLAlchemy
import os
from dotenv import load_dotenv
from datetime import datetime
load_dotenv()
import qrcode
import io
app = Flask(__name__)
DATABASE_URL = os.getenv("DATABASE_URL")
if DATABASE_URL:
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)
    app.config['SQLALCHEMY_DATABASE_URI'] = DATABASE_URL
else:
    app.config['SQLALCHEMY_DATABASE_URI'] = f"postgresql+psycopg2://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)
class URL(db.Model):
    id = db.Column(db.Integer, primary_key = True)
    long_url = db.Column(db.String, nullable = False)
    short_url = db.Column(db.String(20),  nullable= False, unique=True)
    clicks= db.Column(db.Integer, default=0)
    created_at= db.Column(db.DateTime, default = datetime.utcnow)
    last_accessed= db.Column(db.DateTime)

with app.app_context():
    db.create_all()
@app.route("/")
def greet():
    return render_template("shorten.html")
def GSC(length=6):
        characters = string.ascii_letters + string.digits
        return"".join(random.choices(characters,k=length))
@app.route("/shorten", methods=["POST"])
def shorten():
    original_url = request.form.get("url")

    if not original_url:
        return render_template("shorten.html", error="Please enter a URL")
    if not original_url.startswith(("http://", "https://")):
        original_url = "http://" + original_url
    if not validators.url(original_url):
        return render_template("shorten.html", error="Invalid URL. Please enter a valid link.")
    custom_code = request.form.get("custom_code")
    if custom_code:
        short_code = custom_code
        if not short_code.isalnum():
            return render_template("shorten.html", error="Only letters and numbers allowed!")
        if len(short_code) > 10:
            return render_template("shorten.html", error="Max length is 10 characters")
        exist = URL.query.filter_by(short_url=short_code).first()
        if exist:
            return render_template("shorten.html", error="Short code already taken!")
    else:
        while True:
            short_code = GSC()
            exist = URL.query.filter_by(short_url=short_code).first()
            if not exist:
                break

    
    new_url = URL(long_url=original_url, short_url=short_code)
    db.session.add(new_url)
    db.session.commit()

    return render_template("shorten.html", short_code=short_code)
@app.route("/qr/<short_code>")
def genQR(short_code):
    short_url= request.host_url+short_code
    img= qrcode.make(short_url)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return send_file(buf, mimetype="image/png")

@app.route("/go")
def go():
    code = request.args.get("code")
    url_entry = URL.query.filter_by(short_url=code).first()
    if url_entry:
        return redirect(url_entry.long_url)
    else:
        return abort(404, description="URl not found")
@app.route("/<short_code>")
def RSC(short_code):
    url_entry = URL.query.filter_by(short_url=short_code).first()
    if url_entry:
        url_entry.clicks+=1
        url_entry.last_accessed= datetime.utcnow()
        db.session.commit()
        return redirect(url_entry.long_url)
    else:
        return abort(404, description="Short URl not found")
@app.route("/analytics")
def analytics():
    short_code = request.args.get("code")
    url_entry= URL.query.filter_by(short_url=short_code).first()
    if not url_entry:
        return abort(404)
    return render_template(
        "analytics.html",
        short_code= short_code,
        long_url= url_entry.long_url,
        clicks =url_entry.clicks,
        created_at= url_entry.created_at,
        last_accessed= url_entry.last_accessed
    )
if __name__ == "__main__":
    app.run()
