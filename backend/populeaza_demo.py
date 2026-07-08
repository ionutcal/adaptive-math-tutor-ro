"""
Script de populare a bazei de date cu elevi demo, progrese aleatorii și istoric variat.

Folosit pentru pregătirea unei prezentări sau pentru testarea panoului profesorului cu o clasă
de mărime reală.

"""

import random
from datetime import datetime, timedelta
from werkzeug.security import generate_password_hash

from app import app, db
from baza_date import Elev, Profesor, Progres, Nota, Istoric

# ============== CONFIGURARE ==============
NUMAR_ELEVI = 24
CLASE_LITERE = [(5, 'A'), (5, 'B'), (6, 'A'), (6, 'B'), (7, 'A'), (8, 'A')]
PAROLA_DEMO = "demo1234"
CATEGORII = ['macro_aritmetica', 'macro_algebra', 'macro_geometrie']
CATEGORII_MICRO = {
    'macro_aritmetica': ['adunare_scadere', 'inmultire_impartire', 'ordinea_op', 'unitati_masura'],
    'macro_algebra': ['fractii_ordinare', 'fractii_zecimale', 'procente_proportii', 'grad1', 'puteri'],
    'macro_geometrie': ['geometrie_plana', 'triunghi_patrulater', 'cercuri']
}
PROFIL_LACUNE_PROCENT = 25  # procentul de elevi care vor avea lacune detectabile

NUME_PRENUME = [
    "Andrei Popescu", "Maria Ionescu", "Alexandru Dumitrescu", "Elena Pop",
    "Mihai Stoica", "Ana Marin", "Radu Constantinescu", "Ioana Vasilescu",
    "Cristian Munteanu", "Andreea Diaconu", "Vlad Florea", "Bianca Petrescu",
    "Răzvan Tudor", "Sofia Stanciu", "Tudor Niculescu", "Daria Mihăilescu",
    "Cătălin Gheorghe", "Roxana Iordache", "George Voinea", "Diana Ungureanu",
    "Bogdan Lazăr", "Alexandra Hălmăgean", "Stefan Călinescu", "Ileana Predoiu",
    "Octavian Sandu", "Carmen Dragomir", "Florin Apostol", "Nicoleta Albu",
    "Adrian Ștefan", "Anca Tomescu",
]


def random_data_in_ultimele(zile):
    """Returnează o dată aleatoare din ultimele `zile` zile."""
    inapoi = random.randint(0, zile)
    ore = random.randint(8, 20)
    minute = random.randint(0, 59)
    return datetime.now() - timedelta(days=inapoi, hours=ore, minutes=minute)


def creeaza_progres(elev_id, profil):
    """Creează înregistrări de progres pe cele 3 categorii principale, conform profilului."""
    # profil: 'echilibrat' / 'puternic_aritmetica' / 'slab_general' / 'avansat'
    if profil == 'echilibrat':
        valori = (random.randint(45, 65), random.randint(40, 60), random.randint(35, 55))
    elif profil == 'puternic_aritmetica':
        valori = (random.randint(70, 95), random.randint(25, 50), random.randint(20, 45))
    elif profil == 'slab_general':
        valori = (random.randint(5, 30), random.randint(5, 25), random.randint(5, 25))
    elif profil == 'avansat':
        valori = (random.randint(75, 100), random.randint(70, 95), random.randint(65, 90))
    else:
        valori = (random.randint(20, 80), random.randint(20, 80), random.randint(20, 80))

    for macro, val in zip(CATEGORII, valori):
        db.session.add(Progres(elev_id=elev_id, materie=macro, nivel=val))


def creeaza_istoric_normal(elev_id, profil):
    """Creează 15-30 de înregistrări în Istoric, distribuite pe categorii micro."""
    numar = random.randint(15, 30)
    sanse_corect = {
        'echilibrat': 0.65,
        'puternic_aritmetica': 0.7,
        'slab_general': 0.35,
        'avansat': 0.85,
    }.get(profil, 0.5)

    for _ in range(numar):
        macro = random.choice(CATEGORII)
        micro = random.choice(CATEGORII_MICRO[macro])
        este_corect = random.random() < sanse_corect
        status = 'corect' if este_corect else 'gresit'
        db.session.add(Istoric(
            elev_id=elev_id,
            materie=micro,
            enunt=f"Exercițiu de {micro.replace('_', ' ')} (demo)",
            tip_rezolvare=random.choice(['text', 'poza', 'tabla']),
            rezolvare_elev="rezolvare demo",
            status=status,
            feedback_ai="Feedback generat în pregătirea demonstrației (cont demo).",
            data=random_data_in_ultimele(40),
        ))


def creeaza_lacuna_artificiala(elev_id):
    """Adaugă o succesiune de 3-5 greșeli consecutive recente pe o categorie tematică,
    care va fi detectată de algoritmul de lacune."""
    categorie_micro = random.choice([
        'fractii_ordinare', 'grad1', 'puteri', 'triunghi_patrulater', 'inmultire_impartire'
    ])
    numar_greseli = random.randint(3, 5)
    for offset in range(numar_greseli):
        db.session.add(Istoric(
            elev_id=elev_id,
            materie=categorie_micro,
            enunt=f"Exercițiu cu greșeală repetată ({categorie_micro})",
            tip_rezolvare='text',
            rezolvare_elev="rezolvare cu eroare",
            status='gresit',
            feedback_ai="Verifică pașii intermediari.",
            data=datetime.now() - timedelta(hours=offset),
        ))


def creeaza_note_aleatoare(elev_id, profesori_nume):
    """Acordă 0-3 note manuale aleatoare elevului, de la profesori demo."""
    pentru_acordat = random.randint(0, 3)
    for _ in range(pentru_acordat):
        nume_prof = random.choice(profesori_nume) if profesori_nume else None
        sursa = f"Prof. {nume_prof}" if nume_prof else "Sistem Testare"
        db.session.add(Nota(
            elev_id=elev_id,
            materie=random.choice(CATEGORII),
            valoare=random.randint(5, 10),
            acordata_de=sursa,
            data=random_data_in_ultimele(30),
        ))


def populeaza():
    with app.app_context():
        # Pentru notele "Prof. ..." folosim numele profesorilor reali existenți, dacă există.
        profesori_nume = [p.nume for p in Profesor.query.all()]

        nume_disponibile = list(NUME_PRENUME)
        random.shuffle(nume_disponibile)
        creați = []

        for i in range(NUMAR_ELEVI):
            nume = nume_disponibile[i % len(nume_disponibile)]
            sufix = i // len(nume_disponibile)
            username = f"{nume.split()[0].lower()}.{nume.split()[-1].lower()}"
            if sufix:
                username += str(sufix)

            # Evităm duplicatele dacă rulezi scriptul de două ori.
            if Elev.query.filter_by(username=username).first():
                continue

            clasa, litera = random.choice(CLASE_LITERE)
            profil = random.choices(
                ['echilibrat', 'puternic_aritmetica', 'slab_general', 'avansat'],
                weights=[40, 25, 20, 15], k=1
            )[0]

            elev = Elev(
                username=username,
                nume=nume,
                parola=generate_password_hash(PAROLA_DEMO, method='pbkdf2:sha256'),
                clasa=clasa,
                litera=litera,
                test_initial_completat=True,
            )
            db.session.add(elev)
            db.session.flush()  # ca să obținem elev.id

            creeaza_progres(elev.id, profil)
            creeaza_istoric_normal(elev.id, profil)
            creeaza_note_aleatoare(elev.id, profesori_nume)

            # Pentru un procent din elevi forțăm o lacună artificială recentă.
            if random.randint(1, 100) <= PROFIL_LACUNE_PROCENT:
                creeaza_lacuna_artificiala(elev.id)

            creați.append((nume, f"{clasa}{litera}", profil))

        db.session.commit()

        print(f"✅ Am creat {len(creați)} elevi demo. Parola pentru toți: '{PAROLA_DEMO}'")
        print("\nDistribuția pe clase și profile:")
        for nume, clasa, profil in creați:
            print(f"  • {nume:30}  clasa {clasa:3}  profil {profil}")


if __name__ == "__main__":
    populeaza()
