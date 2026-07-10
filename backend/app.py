from flask import Flask, request, jsonify, render_template, session
from google import genai
from PIL import Image
import random
import os
import uuid
import json
import time
from urllib.parse import quote_plus
from dotenv import load_dotenv
from datetime import date
import base64
from io import BytesIO
from werkzeug.security import generate_password_hash, check_password_hash
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_chroma import Chroma
# Importăm baza de date și funcțiile din fișierele noastre modulare
from baza_date import db, Elev, Profesor, Progres, Nota, Istoric
from exercitii import genereaza_problema_math, genereaza_problema_saptamanii

# Algoritmul de hashing folosit pentru parole.
# Folosim pbkdf2:sha256 pentru că `scrypt` (default-ul din Werkzeug 3+) nu e
# disponibil pe Python compilat cu LibreSSL (cazul macOS + Python 3.9).
PASS_HASH_METHOD = 'pbkdf2:sha256'


try:
    from pillow_heif import register_heif_opener
    register_heif_opener()
except ImportError:
    pass

load_dotenv()

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

app = Flask(__name__,
            template_folder=os.path.join(BASE_DIR, 'templates'),
            static_folder=os.path.join(BASE_DIR, 'static'))

# Cheia secretă vine din .env; pentru dezvoltare cădem pe o cheie generată dinamic
# (o singură rulare — la restart sesiunile vechi devin invalide, ceea ce e OK în dev)
app.secret_key = os.getenv('SECRET_KEY') or os.urandom(32)

# MOD DEMO (DEMO_MODE=1): folosit pentru deployment public de prezentare.
# Populeaza automat baza cu conturi si date demo si afiseaza credentialele pe pagina de login.
DEMO_MODE = os.getenv('DEMO_MODE', '0') == '1'

# Configurarea bazei de date, in ordinea prioritatii:
#   1. DATABASE_URL — oferit automat de platformele de hosting (Render, Railway etc.)
#   2. PostgreSQL local, construit din DB_USER / DB_PASS / DB_NAME / DB_HOST
#   3. SQLite (zero configurare) — pentru modul demo sau dezvoltare rapida fara Postgres
database_url = os.getenv('DATABASE_URL', '')
if database_url:
    # SQLAlchemy cere schema 'postgresql://', dar unele platforme dau 'postgres://'
    app.config['SQLALCHEMY_DATABASE_URI'] = database_url.replace('postgres://', 'postgresql://', 1)
elif os.getenv('DB_USER'):
    db_user = quote_plus(os.getenv('DB_USER', ''))
    db_pass = quote_plus(os.getenv('DB_PASS', ''))
    db_name = os.getenv('DB_NAME', '')
    db_host = os.getenv('DB_HOST', 'localhost')
    app.config['SQLALCHEMY_DATABASE_URI'] = f'postgresql://{db_user}:{db_pass}@{db_host}/{db_name}'
else:
    app.config['SQLALCHEMY_DATABASE_URI'] = f"sqlite:///{os.path.join(BASE_DIR, 'tutor.db')}"
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = os.path.join(BASE_DIR, 'static', 'uploads')

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
db.init_app(app)

with app.app_context():
    db.create_all()
    # Creăm contul de admin (profesor principal) la prima rulare.
    # Parola implicită vine din .env (ADMIN_PASSWORD); altfel folosim 'admin' DOAR pentru dev.
    if not Profesor.query.filter_by(username="admin").first():
        parola_admin = os.getenv('ADMIN_PASSWORD', 'admin')
        profesor = Profesor(
            username="admin",
            nume="Admin",
            parola=generate_password_hash(parola_admin, method=PASS_HASH_METHOD)
        )
        db.session.add(profesor)
        db.session.commit()

    # MOD DEMO: populam baza cu un profesor si cativa elevi cu date realiste,
    # ca vizitatorii sa poata explora aplicatia imediat, fara sa creeze conturi.
    if DEMO_MODE and not Elev.query.first():
        prof_demo = Profesor(
            username="profesor", nume="Prof. Demo",
            parola=generate_password_hash("demo1234", method=PASS_HASH_METHOD),
            clase_alocate='["6A"]'
        )
        db.session.add(prof_demo)

        elevi_demo = [
            ("elev",           "Elev Demo",      62, 55, 48),
            ("maria.pop",      "Maria Pop",      85, 78, 90),
            ("andrei.ionescu", "Andrei Ionescu", 40, 25, 33),
            ("ioana.marin",    "Ioana Marin",    70, 66, 52),
        ]
        for username, nume, p_arit, p_alg, p_geo in elevi_demo:
            e = Elev(
                username=username, nume=nume,
                parola=generate_password_hash("demo1234", method=PASS_HASH_METHOD),
                clasa=6, litera="A", test_initial_completat=True
            )
            db.session.add(e)
            db.session.flush()  # obtinem e.id inainte de commit
            for mat, niv in [('macro_aritmetica', p_arit), ('macro_algebra', p_alg), ('macro_geometrie', p_geo)]:
                db.session.add(Progres(elev_id=e.id, materie=mat, nivel=niv))
            db.session.add(Nota(
                elev_id=e.id, materie="[Test Plasament] Inițial",
                valoare=max(1, min(10, (p_arit + p_alg + p_geo) // 30)),
                acordata_de="Sistem Testare"
            ))
            db.session.add(Istoric(
                elev_id=e.id, materie="fractii_ordinare",
                enunt="Calculează: 1/2 + 1/3", tip_rezolvare="text",
                rezolvare_elev="5/6", status="corect",
                feedback_ai="Corect! Ai adus fracțiile la același numitor și ai adunat corect."
            ))
        db.session.commit()
        print("✅ Mod demo activ: conturi 'elev' / 'profesor' (parola: demo1234)")

cheie_secreta = os.getenv("GEMINI_API_KEY")
# timeout (ms): fara el, un apel care se blocheaza tine cererea HTTP deschisa la infinit
# si utilizatorul ramane blocat pe "Se verifica...". Cu timeout, dupa 75s primeste o
# eroare tratata (retry / mesaj prietenos).
client = genai.Client(api_key=cheie_secreta, http_options={'timeout': 75_000}) if cheie_secreta else None

# Modelul principal și ordinea de fallback dacă Gemini returnează erori transiente (503, 429).
# Fallback-ul către un model mai vechi păstrează aplicația funcțională în vârf de încărcare,
# fără a schimba experiența utilizatorului.
# (iulie 2026: gemini-2.5-flash a fost retras de Google; folosim generatia 3.x stabila)
MODEL_PRINCIPAL = 'gemini-3.5-flash'
# Ordinea de fallback: varianta lite stabila ca rezerva finala.
MODELE_FALLBACK = ['gemini-3.1-flash-lite']
ERORI_TRANSIENTE = ('503', '429', 'UNAVAILABLE', 'overloaded', 'RESOURCE_EXHAUSTED', 'high demand')
# Erori care indica un model retras/inexistent: nu re-incercam, trecem direct la fallback.
ERORI_MODEL_INDISPONIBIL = ('404', 'NOT_FOUND', 'not found', 'no longer available')
MAX_INCERCARI = 3
DELAY_RETRY = (0.5, 1.5, 3.0)

def este_eroare_transienta(e):
    """Returnează True dacă excepția pare să fie o problemă temporară a API-ului Gemini."""
    text = str(e)
    return any(marker in text for marker in ERORI_TRANSIENTE)

def este_model_indisponibil(e):
    """Returnează True dacă eroarea indică un model retras sau inexistent (ex. 404)."""
    text = str(e)
    return any(marker in text for marker in ERORI_MODEL_INDISPONIBIL)

def genereaza_cu_retry(contents, model=None):
    """Apelează Gemini cu retry exponențial pe model principal și fallback pe modele alternative.

    Strategia: încearcă modelul principal de 3 ori cu pauze crescătoare. Dacă tot eșuează cu o
    eroare transientă (503, 429, overloaded), trece la următorul model din lista de fallback.
    Erorile non-transiente (autentificare, prompt invalid) sunt propagate imediat fără retry.
    """
    if client is None:
        raise RuntimeError("Clientul Gemini nu este inițializat. Verifică GEMINI_API_KEY.")

    modele = [model or MODEL_PRINCIPAL] + MODELE_FALLBACK
    ultima_eroare = None

    for model_curent in modele:
        for incercare in range(MAX_INCERCARI):
            try:
                return client.models.generate_content(model=model_curent, contents=contents)
            except Exception as e:
                ultima_eroare = e
                if este_model_indisponibil(e):
                    # Modelul a fost retras (ex. 404) — nu are rost sa re-incercam,
                    # trecem direct la urmatorul model din lista de fallback.
                    print(f"❌ Modelul {model_curent} nu mai este disponibil, trec la următorul")
                    break
                if not este_eroare_transienta(e):
                    # Eroare reală (autentificare, prompt malformat) — nu mai încercăm.
                    raise
                # Eroare temporară: așteptăm și încercăm din nou.
                if incercare < MAX_INCERCARI - 1:
                    print(f"⚠️ Gemini ({model_curent}) ocupat, reîncerc în {DELAY_RETRY[incercare]}s (încercarea {incercare+1}/{MAX_INCERCARI})")
                    time.sleep(DELAY_RETRY[incercare])
                else:
                    print(f"❌ Gemini ({model_curent}) ocupat după {MAX_INCERCARI} încercări, trec la fallback")

    # Toate modelele și toate retry-urile au eșuat
    raise ultima_eroare

# Componenta RAG este optionala: daca lipseste cheia API sau baza vectoriala nu poate
# fi initializata (ex. pe un server de demo fara manuale), aplicatia porneste normal,
# doar ca asistentul chat raspunde fara fragmente din manual.
vector_db = None
try:
    embeddings = GoogleGenerativeAIEmbeddings(model="models/gemini-embedding-2", google_api_key=cheie_secreta)
    vector_db = Chroma(
        persist_directory=os.path.join(BASE_DIR, "db_manuale"),
        embedding_function=embeddings
    )
except Exception as e:
    print(f"⚠️ RAG dezactivat (nu s-a putut initializa baza vectoriala): {e}", flush=True)

# Daca baza vectoriala exista dar e GOALA (ex. pe serverul de demo, unde manualele nu
# sunt incluse), dezactivam RAG complet. Altfel, fiecare cautare ar face un apel de
# embedding catre API care poate ramane suspendat si blocheaza /verifica si /chat.
try:
    if vector_db is not None and vector_db._collection.count() == 0:
        print("ℹ️ Baza vectoriala e goala (fara manuale) — RAG dezactivat, aplicatia functioneaza normal.", flush=True)
        vector_db = None
except Exception as e:
    print(f"⚠️ Nu am putut verifica baza vectoriala, dezactivez RAG preventiv: {e}", flush=True)
    vector_db = None

def cauta_in_manual(query, clasa, k=2):
    """Cauta fragmente relevante in manualul clasei elevului.

    Returneaza lista goala instant daca RAG e inactiv (baza vectoriala lipsa sau goala),
    ca sa nu facem apeluri de embedding care pot bloca cererea.
    """
    if vector_db is None:
        return []
    return vector_db.similarity_search(query, k=k, filter={"clasa": clasa})


MACRO_DICT = {
    'macro_aritmetica': ['adunare_scadere', 'inmultire_impartire', 'ordinea_op', 'unitati_masura', 'probleme_text'],
    'macro_algebra': ['fractii_ordinare', 'fractii_zecimale', 'procente_proportii', 'intregi', 'puteri', 'radicale', 'modul', 'calcul_algebric', 'grad1', 'inecuatii', 'sisteme', 'grad2', 'functii', 'probabilitati', 'divizibilitate', 'medii'],
    'macro_geometrie': ['geometrie_plana', 'pitagora_trigo', 'geometrie_spatiu', 'triunghi_patrulater', 'cercuri', 'trigonometrie']
}

# Maparea exercițiilor la clasa la care se predau
GRADE_MAPPING = {
    'adunare_scadere': 4, 'inmultire_impartire': 4, 'ordinea_op': 4, 'unitati_masura': 4, 'probleme_text': 4,
    'fractii_ordinare': 5, 'fractii_zecimale': 5, 'divizibilitate': 5, 'medii': 5, 'geometrie_plana': 5,
    'procente_proportii': 6, 'intregi': 6, 'probabilitati': 6, 'triunghi_patrulater': 6,
    'puteri': 7, 'radicale': 7, 'calcul_algebric': 7, 'grad1': 7, 'sisteme': 7, 'cercuri': 7, 'pitagora_trigo': 7,
    'modul': 8, 'inecuatii': 8, 'grad2': 8, 'functii': 8, 'geometrie_spatiu': 8, 'trigonometrie': 8
}

def filter_by_grade(categories, clasa):
    return [c for c in categories if GRADE_MAPPING.get(c, 8) <= clasa]

def get_macro_category(micro_materie):
    for macro, micros in MACRO_DICT.items():
        if micro_materie in micros: 
            return macro
    return 'macro_aritmetica' 

NUME_CATEGORII_DISPLAY = {
    'adunare_scadere': 'Adunare și Scădere',
    'inmultire_impartire': 'Înmulțire și Împărțire',
    'ordinea_op': 'Ordinea Operațiilor',
    'unitati_masura': 'Unități de Măsură',
    'probleme_text': 'Probleme cu Text',
    'fractii_ordinare': 'Fracții Ordinare',
    'fractii_zecimale': 'Fracții Zecimale',
    'divizibilitate': 'Divizibilitate',
    'medii': 'Medii',
    'geometrie_plana': 'Geometrie Plană',
    'procente_proportii': 'Procente și Proporții',
    'intregi': 'Numere Întregi',
    'probabilitati': 'Probabilități',
    'triunghi_patrulater': 'Triunghi și Patrulater',
    'puteri': 'Puteri',
    'radicale': 'Radicali',
    'calcul_algebric': 'Calcul Algebric',
    'grad1': 'Ecuații de Gradul I',
    'sisteme': 'Sisteme de Ecuații',
    'cercuri': 'Cercuri',
    'pitagora_trigo': 'Pitagora și Trigonometrie',
    'modul': 'Modul',
    'inecuatii': 'Inecuații',
    'grad2': 'Ecuații de Gradul II',
    'functii': 'Funcții',
    'geometrie_spatiu': 'Geometrie în Spațiu',
    'trigonometrie': 'Trigonometrie',
    'macro_aritmetica': 'Aritmetică',
    'macro_algebra': 'Algebră',
    'macro_geometrie': 'Geometrie',
}


def formateaza_materie(materie_raw):
    """Returnează numele afișat pentru o categorie tematică."""
    if not materie_raw:
        return materie_raw
    # Eliminăm prefixele de etichetă internă pentru cazul în care apar
    curat = materie_raw.replace('[TEST] ', '').replace('[DIAGNOSTIC] ', '').replace('[AI] ', '')
    return NUME_CATEGORII_DISPLAY.get(curat, curat.replace('_', ' ').title())


def detecteaza_lacune(elev_id):
    """Detectează lacunele unui elev și returnează alertele formatate cu nume citibile."""
    istoric = Istoric.query.filter_by(elev_id=elev_id).order_by(Istoric.data.desc()).all()
    alerte = []
    verificare = {}

    for i in istoric:
        if "[TEST]" in i.materie or "[DIAGNOSTIC]" in i.materie:
            continue

        capitol = i.materie
        if capitol not in verificare:
            verificare[capitol] = {'greseli': 0, 'activ': True}

        if verificare[capitol]['activ']:
            if i.status == 'gresit':
                verificare[capitol]['greseli'] += 1
                if verificare[capitol]['greseli'] >= 3:
                    nume_frumos = formateaza_materie(capitol)
                    alerte.append(
                        f"Atenție: Elevul a greșit ultimele {verificare[capitol]['greseli']} "
                        f"exerciții consecutive la {nume_frumos}."
                    )
                    verificare[capitol]['activ'] = False
            elif i.status == 'corect':
                verificare[capitol]['activ'] = False

    return alerte


def calculeaza_progres_si_nota(elev_id):
    nivele = Progres.query.filter_by(elev_id=elev_id).all()
    puncte_competenta = sum([p.nivel for p in nivele]) if nivele else 0
    procent_nivele = (puncte_competenta / 300.0) * 30 if nivele else 0

    toate_notele = Nota.query.filter_by(elev_id=elev_id).all()
    
    # Notele de Sistem (Teste, Diagnostic, AI) -> nu sunt date de "Prof."
    note_sistem = [n.valoare for n in toate_notele if not n.acordata_de or not n.acordata_de.startswith("Prof.")]
    medie_sistem = sum(note_sistem) / len(note_sistem) if note_sistem else 0
    procent_sistem = (medie_sistem / 10.0) * 30

    # Notele date manual de Profesor (40% pondere)
    note_prof = [n.valoare for n in toate_notele if n.acordata_de and n.acordata_de.startswith("Prof.")]
    medie_prof = sum(note_prof) / len(note_prof) if note_prof else 0
    procent_prof = (medie_prof / 10.0) * 40

    progres_global = int(procent_nivele + procent_sistem + procent_prof)
    
    # Nota reflectă progresul
    nota_finala = max(1, min(10, int(progres_global / 10) + 1))

    return progres_global, nota_finala

# ==========================================
# RUTE PENTRU AUTENTIFICARE ȘI STATUS
# ==========================================
@app.route('/')
def index(): 
    return render_template('testare.html', demo_mode=DEMO_MODE)

@app.route('/login', methods=['POST'])
def login():
    date = request.json
    username = date.get('username')
    parola = date.get('parola')

    # Căutăm mai întâi în tabelul Profesorilor
    prof = Profesor.query.filter_by(username=username).first()
    if prof and check_password_hash(prof.parola, parola):
        session['prof_id'] = prof.id
        session['is_admin'] = True
        return jsonify({'succes': True})

    # Dacă nu este profesor, căutăm în tabelul Elevilor
    elev = Elev.query.filter_by(username=username).first()
    if elev and check_password_hash(elev.parola, parola):
        session['elev_id'] = elev.id
        session.pop('istoric_chat', None)
        session['is_admin'] = False
        return jsonify({'succes': True})

    # Dacă nu am găsit nimic în niciun tabel sau parola e greșită
    return jsonify({'eroare': 'Date incorecte!'}), 401

@app.route('/register', methods=['POST'])
def register():
    try:
        date = request.json
        username = date.get('username')
        nume = date.get('nume')
        parola = date.get('parola')
        
        # Nu lăsăm utilizatorul să creeze conturi goale
        if not username or not nume or not parola:
            return jsonify({'eroare': 'Toate câmpurile sunt obligatorii!'}), 400
            
        # Verificăm ca username-ul să nu existe deja (nici la profesori, nici la elevi)
        if Elev.query.filter_by(username=username).first() or Profesor.query.filter_by(username=username).first(): 
            return jsonify({'eroare': 'Username luat. Alege altul.'}), 409
            
        este_profesor = bool(date.get('este_profesor', False))
        
        if este_profesor:
            # Creăm contul direct în tabelul Profesor
            nou_prof = Profesor(
                username=username,
                nume=nume,
                parola=generate_password_hash(parola, method=PASS_HASH_METHOD)
            )
            db.session.add(nou_prof)
            db.session.commit()
            
            session['prof_id'] = nou_prof.id
            session['is_admin'] = True
            
        else:
            # Creăm contul în tabelul Elev
            clasa_data = date.get('clasa')
            
            # Respingem cererea dacă clasa lipsește
            if not clasa_data or str(clasa_data).strip() == "":
                return jsonify({'eroare': 'Trebuie să alegi clasa la care ești!'}), 400
                
            try:
                clasa_elev = int(clasa_data)
            except (TypeError, ValueError):
                return jsonify({'eroare': 'Clasă invalidă!'}), 400

            litera_clasa = date.get('litera', 'A') 
            
            nou_elev = Elev(
                username=username,
                nume=nume,
                parola=generate_password_hash(parola, method=PASS_HASH_METHOD),
                test_initial_completat=False,
                clasa=clasa_elev,
                litera=litera_clasa
            )
            db.session.add(nou_elev)
            db.session.commit()
            
            # Inițializăm progresul doar pentru elev
            for mat in ['macro_aritmetica', 'macro_algebra', 'macro_geometrie']: 
                db.session.add(Progres(elev_id=nou_elev.id, materie=mat, nivel=0))
            db.session.commit()
            
            session['elev_id'] = nou_elev.id
            session['is_admin'] = False
            
        return jsonify({'succes': True})
        
    except Exception as e:
        db.session.rollback() # Previne blocarea bazei de date în caz de eroare
        return jsonify({'eroare': f'Eroare baza de date: {str(e)}'}), 500

@app.route('/logout', methods=['POST'])
def logout(): 
    session.clear() # Șterge TOT din memorie, inclusiv blocajul de corectare!
    return jsonify({'succes': True})

@app.route('/unlock_corectare', methods=['POST'])
def unlock_corectare():
    # Doar utilizatorul logat poate să-și deblocheze propria sesiune
    if 'elev_id' not in session and 'prof_id' not in session:
        return jsonify({'eroare': 'Nelogat'}), 401
    session.pop('corectare_diagnostic', None)
    session.modified = True
    return jsonify({'succes': True})

@app.route('/update_profile', methods=['POST'])
def update_profile():
    if 'elev_id' in session:
        user = Elev.query.get(session['elev_id'])
    elif 'prof_id' in session:
        user = Profesor.query.get(session['prof_id'])
    else:
        return jsonify({'eroare': 'Nelogat'}), 401

    user.nume = request.form.get('nume', user.nume)
    user.username = request.form.get('username', user.username)
    
    parola_noua = request.form.get('parola')
    if parola_noua and parola_noua.strip() != "":
        user.parola = generate_password_hash(parola_noua.strip(), method=PASS_HASH_METHOD)
        
    if 'elev_id' in session:
        user.clasa = int(request.form.get('clasa', user.clasa))

    # Ștergerea pozei de profil are prioritate față de o eventuală încărcare nouă.
    sterge_poza = request.form.get('sterge_poza') == 'true'
    if sterge_poza:
        user.poza_profil = ""
    else:
        fisier = request.files.get('poza_profil')
        if fisier:
            img = Image.open(fisier)
            if img.mode != 'RGB':
                img = img.convert('RGB')
            nume_fisier = "profil_" + str(uuid.uuid4()) + ".jpg"
            cale = os.path.join(app.config['UPLOAD_FOLDER'], nume_fisier)
            img.save(cale, "JPEG")
            user.poza_profil = f"/static/uploads/{nume_fisier}"

    db.session.commit()
    return jsonify({'succes': True})

@app.route('/status', methods=['GET'])
def status():
    # Verificăm dacă e logat un profesor
    if 'prof_id' in session:
        prof = Profesor.query.get(session['prof_id'])
        if prof:
            return jsonify({
                'logat': True, 'is_admin': True, 
                'nume': prof.nume, 'username': prof.username, 
                'poza_profil': prof.poza_profil
            })

    # Verificăm dacă e logat un elev
    if 'elev_id' not in session: 
        return jsonify({'logat': False})
    
    elev = Elev.query.get(session['elev_id'])
    if not elev:
        session.pop('elev_id', None)
        return jsonify({'logat': False})
    
    # Calculăm progresul strict pentru elev
    progres_global, nota_finala = calculeaza_progres_si_nota(elev.id)
    note = Nota.query.filter_by(elev_id=elev.id).order_by(Nota.data.desc()).all()
    istoric = Istoric.query.filter_by(elev_id=elev.id).order_by(Istoric.data.desc()).limit(30).all()
    
    istoric_formatat = [{'materie': i.materie, 'enunt': i.enunt, 'tip_rezolvare': i.tip_rezolvare, 'rezolvare_elev': i.rezolvare_elev, 'status': i.status, 'feedback_ai': i.feedback_ai, 'data': i.data.strftime("%d/%m/%Y %H:%M") if i.data else ""} for i in istoric]
    
    # Extragem progresul pe fiecare materie
    progrese = Progres.query.filter_by(elev_id=elev.id).all()
    detalii_progres = {
        'Aritmetică': next((p.nivel for p in progrese if p.materie == 'macro_aritmetica'), 0),
        'Algebră': next((p.nivel for p in progrese if p.materie == 'macro_algebra'), 0),
        'Geometrie': next((p.nivel for p in progrese if p.materie == 'macro_geometrie'), 0)
    }
        
    return jsonify({
        'logat': True, 'is_admin': False, 'nume': elev.nume, 'username': elev.username,
        'test_completat': elev.test_initial_completat, 'clasa': elev.clasa, 'litera': elev.litera,
        'poza_profil': elev.poza_profil,
        'progres_global': progres_global, 'nota_finala': nota_finala,
        'progres_detaliat': detalii_progres, # NOU
        'corectare_in_curs': session.get('corectare_diagnostic', False), # NOU: Verificăm dacă AI-ul muncește
        'note': [{'materie': n.materie, 'valoare': n.valoare, 'acordata_de': n.acordata_de} for n in note],
        'istoric': istoric_formatat
    })

@app.route('/lock_corectare', methods=['POST'])
def lock_corectare():
    if 'elev_id' in session:
        session['corectare_diagnostic'] = True
    return jsonify({'succes': True})

# ==========================================
# RUTE PENTRU PROFESOR (CATALOG)
# ==========================================

@app.route('/api/profesor/clase', methods=['GET', 'POST'])
def gestionare_clase_profesor():
    if 'prof_id' not in session:
        return jsonify({'eroare': 'Acces interzis'}), 403
    
    profesor = Profesor.query.get(session['prof_id'])
    
    if request.method == 'POST':
        date = request.json
        clase_noi = date.get('clase', [])
        profesor.clase_alocate = json.dumps(clase_noi)
        db.session.commit()
        return jsonify({'succes': True})
    
    try:
        clase = json.loads(profesor.clase_alocate) if profesor.clase_alocate else []
    except (TypeError, ValueError, json.JSONDecodeError):
        clase = []
        
    return jsonify({'clase': clase})


@app.route('/api/elevi', methods=['GET'])
def get_elevi():
    if 'prof_id' not in session: 
        return jsonify({'eroare': 'Acces interzis'}), 403
        
    profesor = Profesor.query.get(session['prof_id'])
    try:
        clase_permise = json.loads(profesor.clase_alocate) if profesor.clase_alocate else []
    except (TypeError, ValueError, json.JSONDecodeError):
        clase_permise = []
        
    # Dacă profesorul nu are nicio clasă adăugată, nu vede niciun elev
    if not clase_permise:
        return jsonify([])
        
    elevi_filtrati = []
    
    # Parcurgem fiecare clasă pe care o are
    for cp in clase_permise:
        cifra_str = ''.join(filter(str.isdigit, cp))
        litera = ''.join(filter(str.isalpha, cp)).upper()
        
        if cifra_str:
            cifra = int(cifra_str)
            # Căutăm doar elevii din această clasă și literă
            elevi = Elev.query.filter_by(clasa=cifra, litera=litera).all()
            for e in elevi:
                p, n = calculeaza_progres_si_nota(e.id)
                alerte = detecteaza_lacune(e.id)
                elevi_filtrati.append({
                    'id': e.id, 'nume': e.nume, 'username': e.username,
                    'clasa': e.clasa, 'litera': e.litera,
                    'progres': p, 'nota_finala': n,
                    'numar_alerte': len(alerte),
                    'alerte_lacune': alerte
                })
                
    # Le returnăm ordonate după progres
    return jsonify(sorted(elevi_filtrati, key=lambda x: x['progres'], reverse=True))

@app.route('/api/elev/<int:id_elev>', methods=['GET'])
def get_detalii_elev(id_elev):
    # Păstrăm verificarea originală pentru profesor
    if 'prof_id' not in session: 
        return jsonify({'eroare': 'Acces interzis'}), 403
        
    elev = Elev.query.get_or_404(id_elev)
    
    # DATE PENTRU GRAFICUL RADAR (Progres pe capitole)
    progrese = Progres.query.filter_by(elev_id=elev.id).all()
    progres_detaliat = {
        'Aritmetică': next((p.nivel for p in progrese if p.materie == 'macro_aritmetica'), 0),
        'Algebră': next((p.nivel for p in progrese if p.materie == 'macro_algebra'), 0),
        'Geometrie': next((p.nivel for p in progrese if p.materie == 'macro_geometrie'), 0)
    }

    # DATE PENTRU GRAFICUL LINIAR (Evoluția notelor - sortate cronologic)
    # Folosim .asc() pentru grafic (de la stânga la dreapta în timp)
    note_cronologic = Nota.query.filter_by(elev_id=elev.id).order_by(Nota.data.asc()).all()
    note_grafic = [{
        'valoare': nt.valoare,
        'data': nt.data.strftime("%d/%m/%Y") if nt.data else ""
    } for nt in note_cronologic]

    # Notele pentru tabel (cele mai recente primele)
    note_tabel = Nota.query.filter_by(elev_id=elev.id).order_by(Nota.data.desc()).all()

    # 3. Algoritmul de identificare a lacunelor (extras în funcția detecteaza_lacune)
    alerte_lacune = detecteaza_lacune(elev.id)

    istoric = Istoric.query.filter_by(elev_id=elev.id).order_by(Istoric.data.desc()).limit(50).all()
    istoric_formatat = [{
        'materie': i.materie, 
        'enunt': i.enunt, 
        'tip_rezolvare': i.tip_rezolvare, 
        'rezolvare_elev': i.rezolvare_elev, 
        'status': i.status, 
        'feedback_ai': i.feedback_ai, 
        'data': i.data.strftime("%d/%m/%Y %H:%M") if i.data else ""
    } for i in istoric[:50]] # Limităm la 50 pentru viteză

    p, n = calculeaza_progres_si_nota(elev.id)

    # Returnăm obiectul JSON extins cu noile date
    return jsonify({
        'nume': elev.nume,
        'clasa': elev.clasa,
        'litera': elev.litera,
        'poza_profil': elev.poza_profil,
        'progres': p,
        'nota_finala': n,
        'progres_detaliat': progres_detaliat, # Pentru Radar Chart
        'note_grafic': note_grafic,           # Pentru Line Chart
        'alerte_lacune': alerte_lacune,       # Pentru zona de alerte
        'note': [{                            # Pentru tabelul de note
            'id': nt.id,
            'materie': nt.materie,
            'valoare': nt.valoare,
            'acordata_de': nt.acordata_de,
            'data': nt.data.strftime("%d/%m/%Y")
        } for nt in note_tabel],
        'istoric': istoric_formatat
    })

@app.route('/api/adauga_nota', methods=['POST'])
def adauga_nota():
    if 'prof_id' not in session: 
        return jsonify({'eroare': 'Acces interzis'}), 403
    profesor = Profesor.query.get(session['prof_id'])
    
    try:
        valoare_nota = int(request.json['valoare'])
    except (ValueError, TypeError):
        return jsonify({'eroare': 'Nota trebuie să fie un număr!'}), 400
        
    if valoare_nota < 1 or valoare_nota > 10:
        return jsonify({'eroare': 'Nota trebuie să fie între 1 și 10!'}), 400
    
    db.session.add(Nota(
        elev_id=request.json['elev_id'], 
        materie=request.json['materie'], 
        valoare=valoare_nota,
        acordata_de=f"Prof. {profesor.nume}"
    ))
    db.session.commit()
    return jsonify({'succes': True})

@app.route('/api/sterge_nota/<int:id_nota>', methods=['DELETE'])
def sterge_nota(id_nota):
    if 'prof_id' not in session:
        return jsonify({'eroare': 'Acces interzis'}), 403

    profesor = Profesor.query.get(session['prof_id'])
    if not profesor:
        return jsonify({'eroare': 'Acces interzis'}), 403

    nota = Nota.query.get_or_404(id_nota)
    sursa = nota.acordata_de or ""

    # Notele de sistem (examene, diagnostic) nu pot fi șterse de profesor.
    if not sursa.startswith("Prof."):
        return jsonify({
            'eroare': 'Această notă a fost emisă automat de sistem (examen sau diagnostic) și nu poate fi ștearsă.'
        }), 403

    # Un profesor poate șterge doar notele pe care le-a acordat el însuși.
    sursa_asteptata = f"Prof. {profesor.nume}"
    if sursa != sursa_asteptata:
        return jsonify({
            'eroare': f'Nu poți șterge note acordate de alți profesori. Această notă a fost emisă de „{sursa}".'
        }), 403

    db.session.delete(nota)
    db.session.commit()
    return jsonify({'succes': True})

# ==========================================
# RUTE PENTRU CHATBOT ȘI AI
# ==========================================
@app.route('/chat', methods=['POST'])
def chat():
    print("→ /chat: cerere primită", flush=True)
    if not client:
        return jsonify({'eroare': 'API Key Lipsă'}), 500
    mesaj_elev = request.json.get('mesaj')
    if not mesaj_elev: 
        return jsonify({'eroare': 'Mesaj gol.'}), 400
        
    # Inițializăm agenda dacă este o conversație nouă
    if 'istoric_chat' not in session:
        session['istoric_chat'] = []
        
    # Notăm întrebarea curentă a elevului în agendă
    session['istoric_chat'].append(f"Elev: {mesaj_elev}")
    
    # Limităm memoria la ultimele 6 mesaje (3 schimburi de replici) pentru a nu supraîncărca API-ul
    if len(session['istoric_chat']) > 6:
        session['istoric_chat'] = session['istoric_chat'][-6:]
        
    istoric_formatat = "\n".join(session['istoric_chat'])

    # RAG: recuperăm fragmente din manualul clasei elevului, dacă utilizatorul este autentificat ca elev.
    context_manual = ""
    clasa_elev = None
    if 'elev_id' in session:
        elev = Elev.query.get(session['elev_id'])
        if elev:
            clasa_elev = elev.clasa
            try:
                # Combinăm ultimele 3 replici cu noul mesaj pentru o căutare semantică mai bună.
                ultimele = session['istoric_chat'][-3:]
                interogare_rag = " ".join(ultimele)
                docs = cauta_in_manual(interogare_rag, clasa_elev)
                if docs:
                    context_manual = (
                        f"\nINFO DIN MANUALUL DE CLASA A {clasa_elev}-A "
                        f"(folosește aceste fragmente dacă sunt relevante pentru întrebare):\n"
                    )
                    context_manual += "\n---\n".join([d.page_content for d in docs])
            except Exception as e:
                print(f"⚠️ Eroare RAG la chat: {e}")
                # Continuăm fără context, conversația merge oricum.

    referinta_clasa = (
        f"Elevul este în clasa a {clasa_elev}-a. Adaptează explicațiile la nivelul lui."
        if clasa_elev else
        "Elevul nu este autentificat; răspunde general pentru clasele I până la a VIII-a."
    )

    prompt_sistem = f"""
    Ești un profesor de matematică prietenos, empatic și răbdător pentru elevii de gimnaziu.
    {referinta_clasa}

    REGULI STRICTE:
    1. Răspunde SCURT și LA OBIECT (maxim 3-4 propoziții).
    2. Oferă formule, indicii sau reguli matematice.
    3. NU REZOLVA niciodată o ecuație completă pentru elev. Ajută-l să gândească singur.
    4. Folosește formatare LaTeX (încadrată în $$ pentru blocuri sau $ pentru inline).
    5. Vorbești doar de MATEMATICĂ din clasele 1-8. Nu devia de la subiect.
    6. Când contextul din manual este disponibil, folosește terminologia și metodele din manual pentru a fi consistent cu materia studiată la clasă.

    {context_manual}

    ISTORICUL RECENT AL CONVERSAȚIEI:
    {istoric_formatat}

    Asistent:
    """
    
    try:
        # Trimitem prompt-ul care acum conține tot contextul
        raspuns = genereaza_cu_retry(contents=[prompt_sistem])
        raspuns_text = raspuns.text.strip()
        
        # Salvăm și răspunsul AI-ului în agendă ca să îl țină minte
        session['istoric_chat'].append(f"Asistent: {raspuns_text}")
        session.modified = True # Spunem platformei să salveze modificările din sesiune
        
        return jsonify({'raspuns': raspuns_text})
        
    except Exception as e: 
        # Dacă API-ul pică, ștergem întrebarea curentă din memorie ca să nu decălăm conversația
        if 'istoric_chat' in session and session['istoric_chat']:
            session['istoric_chat'].pop()
            session.modified = True
        return jsonify({'eroare': f'Eroare API: {str(e)}'}), 500

@app.route('/extrage_ecuatie', methods=['POST'])
def extrage_ecuatie():
    if 'imagine' not in request.files:
        return jsonify({'eroare': 'Nu s-a găsit nicio imagine.'}), 400
    fisier_imagine = request.files['imagine']
    try:
        img = Image.open(fisier_imagine)
        if img.mode != 'RGB':
            img = img.convert('RGB')
            
        prompt = """
        Ești un transcriptor extrem de precis. Sarcina ta este transcrierea exactă a unei expresii matematice scrise de mână în format LaTeX.
        REGULI CRITICE:
        1. ANALIZEAZĂ FIECARE CIFRĂ: Nu confunda 4 cu 5, 1 cu 7.
        2. NECUNOSCUTE CU LITERĂ MICĂ: Transformă orice literă mare 'X' sau semn de înmulțire '\\times' care seamănă cu 'x', în litera mică 'x' dacă este vorba de o necunoscută / ecuație.
        3. FĂRĂ HALUCINAȚII: Scrie exact ce vezi. Nu inventa numere noi.
        4. NU REZOLVA: Nu returna soluția ecuației. 
        5. FORMATUL ILEGAL: Nu folosi delimitatori. FĂRĂ ```latex, FĂRĂ \\[ \\], FĂRĂ $ $.
        6. Returnează STRICT codul LaTeX.
        
        Pentru a funcționa corect pe platformă, returnează răspunsul tău sub forma acestui obiect JSON:
        {
            "latex": "transcrierea curată",
            "tip": "alege UNA din: aritmetica, ordinea_op, fractii, fractii_zecimale, unitati_masura, puteri, intregi, divizibilitate, procente, medii, modul, calcul_algebric, geometrie, triunghi_patrulater, cercuri, trigonometrie, geometrie_spatiu, grad1, inecuatii, sisteme, grad2, radicale, functii, probabilitati, probleme_text",
            "nivel": 1
        }
        """
        raspuns = genereaza_cu_retry(contents=[prompt, img])
        text_json = raspuns.text.strip()
        
        if text_json.startswith('```json'): 
            text_json = text_json[7:-3].strip()
        elif text_json.startswith('```'): 
            text_json = text_json[3:-3].strip()
        
        date_extrase = json.loads(text_json)
        return jsonify(date_extrase)
        
    except Exception as e:
        print(f"🔴 EROARE GEMINI (Extragere Poză): {str(e)}")
        return jsonify({'eroare': 'Eroare la procesarea imaginii.'}), 500

# ==========================================
# RUTE PENTRU GENERAREA EXERCIȚIILOR
# ==========================================
@app.route('/obtine_ecuatie', methods=['POST'])
def obtine_ecuatie():
    date = request.get_json(silent=True) or {}
    tip_primit = date.get('tip', 'adunare_scadere')
    mod_joc = date.get('mod', 'competitiv')
    
    clasa = Elev.query.get(session['elev_id']).clasa if 'elev_id' in session else 8
    
    # Filtrare riguroasă după clasa elevului
    if tip_primit in MACRO_DICT: 
        permise = filter_by_grade(MACRO_DICT[tip_primit], clasa)
        tip_final = random.choice(permise) if permise else 'adunare_scadere'
    elif tip_primit == 'macro_toate' or tip_primit == 'aleatoriu':
        toate = MACRO_DICT['macro_aritmetica'] + MACRO_DICT['macro_algebra'] + MACRO_DICT['macro_geometrie']
        permise = filter_by_grade(toate, clasa)
        tip_final = random.choice(permise) if permise else 'adunare_scadere'
    else:
        tip_final = tip_primit

    # Determinăm nivelul în funcție de modul de joc
    if mod_joc == 'freestyle':
        nivel = int(date.get('nivel_freestyle', 1))
    elif mod_joc == 'test_fulger':
        nivel = random.choice([2, 3])
    elif 'elev_id' in session:
        progres = Progres.query.filter_by(elev_id=session['elev_id'], materie=get_macro_category(tip_final)).first()
        scor = progres.nivel if progres else 0
        # Nivel 1 (0-39 pct), Nivel 2 (40-79 pct), Nivel 3 (80-100 pct)
        nivel = 1 if scor < 40 else (2 if scor < 80 else 3)
    else:
        nivel = 1

    latex_final = genereaza_problema_math(tip_final, nivel)
    if not latex_final or latex_final.strip() == "":
        latex_final = "\\text{Rezolvă: } 5 + 5"
        
    return jsonify({'latex': latex_final, 'nivel_curent': nivel, 'tip_rezolvat': tip_final, 'mod': mod_joc})

@app.route('/obtine_examen', methods=['POST'])
def obtine_examen():
    date = request.get_json(silent=True) or {}
    tip_macro = date.get('materie', 'macro_toate')
    nr_intrebari = int(date.get('numar', 5))
    clasa = Elev.query.get(session['elev_id']).clasa if 'elev_id' in session else 8
    
    intrebari = []
    # Memorie pentru a nu repeta exerciții in acelasi test
    exercitii_generate_deja = set()
    
    for _ in range(nr_intrebari):
        if tip_macro in MACRO_DICT:
            permise = filter_by_grade(MACRO_DICT[tip_macro], clasa)
        else:
            toate = MACRO_DICT['macro_aritmetica'] + MACRO_DICT['macro_algebra'] + MACRO_DICT['macro_geometrie']
            permise = filter_by_grade(toate, clasa)
            
        tip_final = random.choice(permise) if permise else 'adunare_scadere'
        nivel = random.choice([2, 3])
        
        # Încercăm de maxim 10 ori să generăm un exercițiu UNIC
        latex = ""
        for incercare in range(10):
            latex = genereaza_problema_math(tip_final, nivel)
            if not latex or latex.strip() == "": 
                latex = f"\\text{{Rezolvă: }} {random.randint(10,50)} - {random.randint(1,9)}"
            
            if latex not in exercitii_generate_deja:
                exercitii_generate_deja.add(latex)
                break # Am gasit unul unic, ieșim din bucla de încercări
                
        intrebari.append({'latex': latex, 'categorie': tip_final, 'nivel': nivel})
        
    return jsonify({'intrebari': intrebari})

@app.route('/get_problema_saptamanii', methods=['GET'])
def get_problema_saptamanii():
    if 'elev_id' not in session: 
        return jsonify({'eroare': 'Nelogat'}), 401
    elev = Elev.query.get(session['elev_id'])
    
    an, saptamana, _ = date.today().isocalendar()
    cod_saptamana = f"{an}-{saptamana}"
    
    deja_facuta = (elev.saptamana_rezolvata == cod_saptamana)
    return jsonify({
        'latex': genereaza_problema_saptamanii(elev.clasa), 
        'facuta': deja_facuta,
        'bonus': "Rezolvă și primești +50 Progres la Exercițiul Curent!"
    })

@app.route('/genereaza_diagnostic', methods=['GET'])
def genereaza_diagnostic():
    try:
        elev_id = session.get('elev_id')
        clasa = Elev.query.get(elev_id).clasa if elev_id else 8
        
        intrebari = []
        exercitii_generate_deja = set()

        for i in range(9):
            # Primele 3 întrebări vor fi mereu de Nivel 1 (bază), restul conform clasei
            if i < 3:
                # Forțăm Aritmetică nivel 1 pentru început
                tip_final = random.choice(MACRO_DICT['macro_aritmetica'])
                nivel = 1
            else:
                toate_permise = filter_by_grade(
                    MACRO_DICT['macro_aritmetica'] + MACRO_DICT['macro_algebra'] + MACRO_DICT['macro_geometrie'], 
                    clasa
                )
                tip_final = random.choice(toate_permise)
                nivel = random.choice([1, 2, 3])
            
            macro = get_macro_category(tip_final)
            
            latex = ""
            for incercare in range(10):
                latex = genereaza_problema_math(tip_final, nivel)
                if latex not in exercitii_generate_deja:
                    exercitii_generate_deja.add(latex)
                    break
            
            intrebari.append({'latex': latex, 'categorie': macro, 'nivel': nivel})
            
        return jsonify({'intrebari': intrebari})
    except Exception as e:
        return jsonify({'eroare': str(e)}), 500

# ==========================================
# RUTE PENTRU EVALUARE (AI CORECTARE)
# ==========================================
@app.route('/sari_peste_diagnostic', methods=['POST'])
def sari_peste_diagnostic():
    if 'elev_id' not in session:
        return jsonify({'eroare': 'Nelogat'}), 401
    elev = Elev.query.get(session['elev_id'])
    if elev:
        elev.test_initial_completat = True
        db.session.commit()
    return jsonify({'succes': True})

@app.route('/verifica', methods=['POST'])
def verifica():
    print("→ /verifica: cerere primită", flush=True)
    if not client:
        return jsonify({'status': 'eroare', 'mesaj': 'API Key Lipsă'})
    
    ecuatie_text = request.form.get('ecuatie')
    metoda_solutie = request.form.get('metoda_solutie') 
    tip_exercitiu = request.form.get('tip_exercitiu') 
    mod_joc = request.form.get('mod')
    
    if not ecuatie_text: 
        return jsonify({'status': 'eroare', 'mesaj': 'Lipsește ecuația.'}), 400

    # --- INTEGRARE MANUAL ---
    context_manual = ""
    clasa_elev = 8 # Fallback
    if 'elev_id' in session:
        elev = Elev.query.get(session['elev_id'])
        if elev:
            clasa_elev = elev.clasa
            try:
                # Căutăm în baza de date vectorială fragmente relevante
                # Filtrăm rezultatele pentru a folosi DOAR manualul clasei elevului
                search_query = f"{tip_exercitiu} {ecuatie_text}"
                docs = cauta_in_manual(search_query, clasa_elev)
                if docs:
                    context_manual = "\nINFO DIN MANUALUL DE CLASA A " + str(clasa_elev) + "-A:\n"
                    context_manual += "\n".join([d.page_content for d in docs])
            except Exception as e:
                print(f"Eroare căutare manual: {e}")
    # ------------------------
    
    prompt_baza = f"""
    Ești un profesor de matematică sever, dar corect.
    EXERCIȚIUL DAT ELEVULUI ESTE: {ecuatie_text}
    
    {context_manual}
    
    REGULI STRICTE DE EVALUARE:
    1. Analizează răspunsul elevului oferit mai jos. Dacă elevul a scris "nu stiu", "nu", "?", texte la întâmplare, a refuzat să răspundă, a dat o glumă sau a greșit calculul, consideră-l GRESIT imediat.
    2. Folosește metodele de rezolvare specifice clasei a {clasa_elev}-a menționate în contextul de mai sus, dacă este disponibil.
    3. Răspunde pe EXACT două rânduri.
    4. Rândul 1: Scrie DOAR unul dintre cuvintele: CORECT, PARTIAL sau GRESIT. Nu adăuga semne de punctuație la final.
    5. Rândul 2: Scrie o scurtă explicație. Dacă a greșit, ajută-l cu un indiciu dar fără să dai răspunsul final.
    """

    try:
        continut = [prompt_baza]
        rezolvare_salvata = ""
        
        if metoda_solutie == 'text':
            sol = request.form.get('solutie')
            if not sol.strip(): 
                return jsonify({'status': 'eroare', 'mesaj': 'Scrie o rezolvare!'})
            continut.append(f"RĂSPUNSUL ELEVULUI ESTE: {sol}")
            rezolvare_salvata = sol
        elif metoda_solutie == 'poza':
            fisier = request.files.get('imagine_solutie')
            if not fisier:
                return jsonify({'status': 'eroare', 'mesaj': 'Nu ai încărcat poza!'})
            img = Image.open(fisier)
            if img.mode != 'RGB': 
                img = img.convert('RGB')
            nume_fisier = str(uuid.uuid4()) + ".jpg" 
            img.save(os.path.join(app.config['UPLOAD_FOLDER'], nume_fisier), "JPEG")
            rezolvare_salvata = f"/static/uploads/{nume_fisier}"
            continut.append("Imaginea de mai jos este rezolvarea elevului:")
            continut.append(img)

        raspuns = genereaza_cu_retry(contents=continut)
        parti = raspuns.text.strip().split('\n', 1)
        status_brut = parti[0].strip().lower()
        mesaj_final = parti[1].strip() if len(parti) > 1 else raspuns.text.strip()
        
        status_final = "corect" if "corect" in status_brut and "gresit" not in status_brut else "partial" if "partial" in status_brut else "gresit"
            
        if 'elev_id' in session:
            elev = Elev.query.get(session['elev_id'])
            if elev:
                db.session.add(Istoric(
                    elev_id=elev.id, materie=tip_exercitiu or 'Necunoscut', enunt=ecuatie_text,
                    tip_rezolvare=metoda_solutie, rezolvare_elev=rezolvare_salvata,
                    status=status_final, feedback_ai=mesaj_final
                ))
                
                if status_final == 'corect':
                    if mod_joc == 'special':
                        an, saptamana, _ = date.today().isocalendar()
                        elev.saptamana_rezolvata = f"{an}-{saptamana}"
                        progrese = Progres.query.filter_by(elev_id=elev.id).all()
                        for p in progrese: 
                            p.nivel = min(100, p.nivel + 5)
                    elif mod_joc == 'competitiv':
                        progres = Progres.query.filter_by(elev_id=elev.id, materie=get_macro_category(tip_exercitiu)).first()
                        if progres: 
                            progres.nivel = min(100, progres.nivel + 3)
                            
                elif status_final == 'gresit' and mod_joc == 'competitiv':
                    progres = Progres.query.filter_by(elev_id=elev.id, materie=get_macro_category(tip_exercitiu)).first()
                    if progres: 
                        progres.nivel = max(0, progres.nivel - 2)
                        
                db.session.commit()
                
        return jsonify({'status': status_final, 'mesaj': mesaj_final})
    except Exception as e:
        print(f"Eroare AI: {str(e)}")
        return jsonify({'status': 'eroare_api', 'mesaj': 'Eroare de conexiune. Încearcă din nou.'})

@app.route('/verifica_test_batch', methods=['POST'])
def verifica_test_batch():
    if 'elev_id' not in session: 
        return jsonify({'eroare': 'Nelogat'}), 401
        
    elev = Elev.query.get(session['elev_id'])
    clasa_elev = elev.clasa if elev else 8 # Extragem clasa o singură dată aici
    
    materie_macro = request.form.get('materie_macro', 'Necunoscut')
    numar_probleme = int(request.form.get('numar_probleme', 0))
    scor_corect = 0

    for i in range(numar_probleme):
        ecuatie = request.form.get(f'ecuatie_{i}')
        categorie = request.form.get(f'categorie_{i}')
        metoda = request.form.get(f'metoda_{i}')
        
        # --- INTEGRARE MANUAL ---
        context_manual = ""
        try:
            search_query = f"{categorie} {ecuatie}"
            docs = cauta_in_manual(search_query, clasa_elev)
            if docs:
                context_manual = "\nINFO DIN MANUALUL DE CLASA A " + str(clasa_elev) + "-A:\n"
                context_manual += "\n".join([d.page_content for d in docs])
        except Exception as e:
            print(f"Eroare căutare manual în batch: {e}")
        # ------------------------
        
        prompt = f"""
        EXERCIȚIUL ESTE: {ecuatie}.
        
        {context_manual}
        
        REGULI: Evaluează răspunsul elevului de mai jos. Dacă spune "nu știu", dă răspunsuri la întâmplare, scrie aberații sau greșește calculul, e GRESIT. 
        Folosește metodele de rezolvare specifice clasei a {clasa_elev}-a menționate în contextul de mai sus, dacă este disponibil.
        TREBUIE SĂ RĂSPUNZI CU STRICT UN CUVÂNT: CORECT sau GRESIT. Nu scrie altceva.
        """
        continut = [prompt]
        rezolvare_salvata = ""

        if metoda == 'text':
            solutie_text = request.form.get(f'solutie_text_{i}', '')
            continut.append(f"RĂSPUNSUL ELEVULUI ESTE: {solutie_text}")
            rezolvare_salvata = solutie_text
        elif metoda == 'poza':
            fisier = request.files.get(f'solutie_fisier_{i}')
            if fisier:
                img = Image.open(fisier)
                if img.mode != 'RGB': 
                    img = img.convert('RGB')
                nume_fisier = str(uuid.uuid4()) + ".jpg"
                img.save(os.path.join(app.config['UPLOAD_FOLDER'], nume_fisier), "JPEG")
                rezolvare_salvata = f"/static/uploads/{nume_fisier}"
                continut.append("Imaginea de mai jos este rezolvarea elevului:")
                continut.append(img)
            else:
                continut.append("RĂSPUNSUL ELEVULUI ESTE: Fără soluție.")
                rezolvare_salvata = "Fără poză"
        elif metoda == 'tabla':
            tabla_data = request.form.get(f'solutie_tabla_{i}')
            if tabla_data and "," in tabla_data:
                header, encoded = tabla_data.split(",", 1)
                img_data = base64.b64decode(encoded)
                img = Image.open(BytesIO(img_data))
                if img.mode != 'RGB': 
                    img = img.convert('RGB')
                
                nume_fisier = "tabla_" + str(uuid.uuid4()) + ".jpg"
                img.save(os.path.join(app.config['UPLOAD_FOLDER'], nume_fisier), "JPEG")
                rezolvare_salvata = f"/static/uploads/{nume_fisier}"
                continut.append("Imaginea de mai jos este desenul elevului pe tabla de scris:")
                continut.append(img)
            else:
                continut.append("RĂSPUNSUL ELEVULUI ESTE: Tablă goală.")
                rezolvare_salvata = "Tablă goală"

        # Helper-ul genereaza_cu_retry tratează intern erorile transiente (503, 429) cu backoff
        # și fallback pe modele alternative. Aici păstrăm doar un nivel extern de gardă.
        try:
            if client:
                raspuns = genereaza_cu_retry(contents=continut)
                raspuns_text = raspuns.text.strip().lower()
                st = "corect" if "corect" in raspuns_text and "gresit" not in raspuns_text else "gresit"
            else:
                st = "gresit"
            if st == "corect":
                scor_corect += 1
            db.session.add(Istoric(elev_id=session['elev_id'], materie=f"[TEST] {categorie}", enunt=ecuatie, tip_rezolvare=metoda, rezolvare_elev=rezolvare_salvata, status=st, feedback_ai="Evaluare Automată Examen"))
        except Exception:
            db.session.add(Istoric(elev_id=session['elev_id'], materie=f"[TEST] {categorie}", enunt=ecuatie, tip_rezolvare=metoda, rezolvare_elev=rezolvare_salvata, status="gresit", feedback_ai="Sistem AI temporar indisponibil. Acest item nu a fost notat."))
        time.sleep(0.5)

    nota_calc = max(1, min(10, int((scor_corect / numar_probleme) * 10)))
    db.session.add(Nota(
        elev_id=session['elev_id'],
        materie=f"[Test] {materie_macro}",
        valoare=nota_calc,
        acordata_de="Sistem Testare"
    ))
    db.session.commit()
    return jsonify({'succes': True, 'scor': scor_corect, 'nota': nota_calc})

@app.route('/evalueaza_diagnostic', methods=['POST'])
def evalueaza_diagnostic():
    if 'elev_id' not in session: 
        return jsonify({'eroare': 'Nelogat'}), 401
        
    elev = Elev.query.get(session['elev_id'])
    clasa_elev = elev.clasa if elev else 8
        
    scoruri = {'macro_aritmetica': 0, 'macro_algebra': 0, 'macro_geometrie': 0}
    numar_probleme = int(request.form.get('numar_probleme', 9))
    corecte = 0
    
    for i in range(numar_probleme):
        ecuatie = request.form.get(f'ecuatie_{i}')
        categorie = request.form.get(f'categorie_{i}')
        nivel = int(request.form.get(f'nivel_{i}', 1)) 
        metoda = request.form.get(f'metoda_{i}', 'text')
        
        # --- INTEGRARE MANUAL ---
        context_manual = ""
        try:
            search_query = f"{categorie} {ecuatie}"
            docs = cauta_in_manual(search_query, clasa_elev)
            if docs:
                context_manual = "\nINFO DIN MANUALUL DE CLASA A " + str(clasa_elev) + "-A:\n"
                context_manual += "\n".join([d.page_content for d in docs])
        except Exception as e:
            print(f"Eroare căutare manual în diagnostic: {e}")
        # ------------------------
        
        prompt = f"""
        EXERCIȚIUL ESTE: {ecuatie}.
        
        {context_manual}
        
        REGULI: Evaluează răspunsul elevului de mai jos. Dacă spune "nu știu", dă răspunsuri la întâmplare, scrie aberații sau greșește calculul, e GRESIT. 
        Folosește metodele de rezolvare specifice clasei a {clasa_elev}-a menționate în contextul de mai sus, dacă este disponibil.
        TREBUIE SĂ RĂSPUNZI CU STRICT UN CUVÂNT: CORECT sau GRESIT. Nu scrie altceva.
        """
        continut = [prompt]
        rezolvare_salvata = ""

        if metoda == 'text':
            solutie_text = request.form.get(f'solutie_text_{i}', '')
            continut.append(f"RĂSPUNSUL ELEVULUI ESTE: {solutie_text}")
            rezolvare_salvata = solutie_text
        elif metoda == 'poza':
            fisier = request.files.get(f'solutie_fisier_{i}')
            if fisier:
                img = Image.open(fisier)
                if img.mode != 'RGB': 
                    img = img.convert('RGB')
                nume_fisier = str(uuid.uuid4()) + ".jpg"
                img.save(os.path.join(app.config['UPLOAD_FOLDER'], nume_fisier), "JPEG")
                rezolvare_salvata = f"/static/uploads/{nume_fisier}"
                continut.append("Imaginea de mai jos este rezolvarea elevului:")
                continut.append(img)
            else:
                continut.append("RĂSPUNSUL ELEVULUI ESTE: Fără soluție.")
                rezolvare_salvata = "Fără poză"
        elif metoda == 'tabla':
            tabla_data = request.form.get(f'solutie_tabla_{i}')
            if tabla_data and "," in tabla_data:
                header, encoded = tabla_data.split(",", 1)
                img_data = base64.b64decode(encoded)
                img = Image.open(BytesIO(img_data))
                if img.mode != 'RGB': 
                    img = img.convert('RGB')

                nume_fisier = "diag_tabla_" + str(uuid.uuid4()) + ".jpg"
                img.save(os.path.join(app.config['UPLOAD_FOLDER'], nume_fisier), "JPEG")
                rezolvare_salvata = f"/static/uploads/{nume_fisier}"
                continut.append("Imaginea de mai jos este desenul elevului pe tabla de scris:")
                continut.append(img)
            else:
                rezolvare_salvata = "Tablă goală"

        este_corect = False
        try:
            if client:
                raspuns = genereaza_cu_retry(contents=continut)
                raspuns_text = raspuns.text.strip().lower()
                if "corect" in raspuns_text and "gresit" not in raspuns_text:
                    este_corect = True
        except Exception:
            # Helper-ul deja a încercat retry + fallback; aici considerăm itemul ne-evaluat.
            este_corect = False
        
        if este_corect: 
            corecte += 1
            scoruri[categorie] += (4 if nivel == 1 else (8 if nivel == 2 else 12))

        db.session.add(Istoric(
            elev_id=session['elev_id'], materie=f"[DIAGNOSTIC] {categorie}", enunt=ecuatie, 
            tip_rezolvare=metoda, rezolvare_elev=rezolvare_salvata, 
            status="corect" if este_corect else "gresit", feedback_ai="Test de Inițiere"
        ))
        time.sleep(0.5)

    session.pop('corectare_diagnostic', None)
    elev = Elev.query.get(session['elev_id'])
    
    if elev:    
        for macro, puncte in scoruri.items():
            progres = Progres.query.filter_by(elev_id=elev.id, materie=macro).first()
            if progres: 
                progres.nivel = min(100, puncte)
        # această modificare se va salva garantat
        elev.test_initial_completat = True
        
        nota_diag = max(1, min(10, int((corecte / numar_probleme) * 10)))
        db.session.add(Nota(
            elev_id=elev.id, 
            materie="[Test Plasament] Inițial", 
            valoare=nota_diag,
            acordata_de="Sistem Testare"
        ))
        
        db.session.commit()
        
    p_global, _ = calculeaza_progres_si_nota(session['elev_id'])
    session.pop('corectare_diagnostic', None)
    session.modified = True
    
    return jsonify({'succes': True, 'scor_obtinut': scoruri, 'corecte': corecte, 'total': numar_probleme, 'progres_real': p_global})

if __name__ == '__main__':
    # debug doar dacă FLASK_DEBUG=1 în .env; default off pentru siguranță
    debug_mode = os.getenv('FLASK_DEBUG', '0') == '1'
    app.run(host='0.0.0.0', port=5001, debug=debug_mode)