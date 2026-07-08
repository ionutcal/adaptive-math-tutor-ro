from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()


class Elev(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    nume = db.Column(db.String(100), nullable=False)
    # 255 caractere pentru a permite hash-uri de parolă (pbkdf2/argon2)
    parola = db.Column(db.String(255), nullable=False)
    clasa = db.Column(db.Integer, default=8)
    litera = db.Column(db.String(5), default="A")
    poza_profil = db.Column(db.String(255), default="")
    test_initial_completat = db.Column(db.Boolean, default=False)
    saptamana_rezolvata = db.Column(db.String(20), default="")

    # Relații cu cascade: dacă șterg elevul, dispar și progrese/note/istoric
    progrese = db.relationship('Progres', backref='elev', cascade='all, delete-orphan')
    note = db.relationship('Nota', backref='elev', cascade='all, delete-orphan')
    istoric = db.relationship('Istoric', backref='elev', cascade='all, delete-orphan')


class Profesor(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    parola = db.Column(db.String(255), nullable=False)
    nume = db.Column(db.String(100), nullable=False)
    clase_alocate = db.Column(db.Text, default='[]')  # Aici salvăm ["5A", "6B"]
    poza_profil = db.Column(db.String(255), nullable=True)


class Progres(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    elev_id = db.Column(db.Integer, db.ForeignKey('elev.id'), nullable=False)
    materie = db.Column(db.String(50), nullable=False)
    # Scala folosită în aplicație e 0-100, deci pornim de la 0
    nivel = db.Column(db.Integer, default=0)


class Nota(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    elev_id = db.Column(db.Integer, db.ForeignKey('elev.id'), nullable=False)
    materie = db.Column(db.String(50), nullable=False)
    valoare = db.Column(db.Integer, nullable=False)
    acordata_de = db.Column(db.String(50), default="Sistem Testare")
    data = db.Column(db.DateTime, default=datetime.now)


class Istoric(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    elev_id = db.Column(db.Integer, db.ForeignKey('elev.id'), nullable=False)
    materie = db.Column(db.String(50), nullable=False)
    enunt = db.Column(db.Text, nullable=False)
    tip_rezolvare = db.Column(db.String(20), nullable=False)
    rezolvare_elev = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(20), nullable=False)
    feedback_ai = db.Column(db.Text, nullable=False)
    data = db.Column(db.DateTime, default=datetime.now)