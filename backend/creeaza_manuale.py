import os
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_chroma import Chroma
from dotenv import load_dotenv

# Încărcăm mediul
load_dotenv()
cheie_secreta = os.getenv("GEMINI_API_KEY")

embeddings = GoogleGenerativeAIEmbeddings(
    model="models/gemini-embedding-2",
    google_api_key=cheie_secreta
)

# Pregătim baza de date și feliatorul de text
vector_db = Chroma(persist_directory="./db_manuale", embedding_function=embeddings)
text_splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=150)

# Parcurgem manualele
for clasa in range(4, 9):
    cale_pdf = f"manuale/manual_{clasa}.pdf"

    if os.path.exists(cale_pdf):
        print(f"Procesez manualul pentru clasa a {clasa}-a...")

        # Eliminăm orice fragmente vechi pentru această clasă, ca să evităm
        # duplicările dacă scriptul e rulat de mai multe ori.
        try:
            vector_db.delete(where={"clasa": clasa})
        except Exception as e:
            print(f"   (nu am putut șterge fragmente vechi pentru clasa {clasa}: {e})")

        loader = PyPDFLoader(cale_pdf)
        pagini = loader.load()

        bucati_text = text_splitter.split_documents(pagini)

        # Verificăm dacă s-a extras text
        if len(bucati_text) == 0:
            print(f"EROARE MANUAL: Manualul de clasa a {clasa}-a pare să fie doar scanat (imagini) sau defect. Nu s-a putut extrage text!")
            continue  # Trecem la clasa următoare fără să dăm crash

        for bucata in bucati_text:
            bucata.metadata['clasa'] = clasa

        vector_db.add_documents(bucati_text)
        print(f"Am adăugat {len(bucati_text)} fragmente pentru clasa a {clasa}-a.")
    else:
        print(f"Nu am găsit fișierul: {cale_pdf}")

print("🎉 Crearea bazei de date s-a încheiat!")