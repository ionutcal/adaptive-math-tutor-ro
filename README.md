# Adaptive Math Tutor

An AI-powered adaptive learning platform for mathematics (grades 4–8), built as my Bachelor's thesis project. It generates personalized exercises, grades handwritten and typed solutions with Gemini, tracks each student's progress with an adaptive difficulty loop, and gives teachers a full dashboard of their classes.

The app is in Romanian and aligned with the Romanian national math curriculum.

## Live demo

**Try it here: [adaptive-math-tutor.onrender.com](https://adaptive-math-tutor.onrender.com)** — no account needed:

| Role | Username | Password |
|---|---|---|
| Student | `elev` | `demo1234` |
| Teacher | `profesor` | `demo1234` |

> Hosted on Render's free tier: the first request after a period of inactivity takes ~30–50 s while the server wakes up. Demo data resets periodically. The textbook-grounded chat (RAG) is disabled in the demo for copyright reasons.

## Demo

**Student experience** — placement test, adaptive exercises, solving by text / photo upload / drawing board, AI chat assistant:

![Student demo](docs/demo_elev.gif)

**Teacher experience** — class management, per-student progress, grade history, detected knowledge gaps:

![Teacher demo](docs/demo_profesor.gif)

## Key features

**Adaptive difficulty loop.** Every answer updates a per-topic mastery score (0–100) with asymmetric increments (+3 correct / −2 wrong) and saturation limits. The score drives exercise difficulty across three levels, so students always work near the edge of their ability. The control loop was validated with synthetic student profiles:

![Adaptive loop simulation](docs/simulare_bucla_adaptiva.png)

**AI grading of free-form solutions.** Students can answer by typing, uploading a photo of their notebook (including iPhone HEIC), or drawing on an in-browser whiteboard. Gemini evaluates the solution and returns structured feedback, with automatic retry and model fallback for transient API errors.

**RAG chat assistant grounded in real textbooks.** The built-in chat answers using fragments retrieved from the student's own grade-level textbook (ChromaDB + Gemini embeddings), so explanations match what the student sees in class:

![RAG pipeline](docs/rag_pipeline.png)

**Placement diagnostics and gap detection.** An initial placement test seeds the mastery scores; the system then flags knowledge gaps (e.g. an 8th grader failing 5th-grade fractions) and surfaces them to the teacher.

**Teacher dashboard.** Class rosters, per-student progress per topic, full exercise history with the AI feedback, manual grading, and a weekly challenge problem.

## Architecture

Three-tier architecture: a single-page frontend (HTML/JS with KaTeX for formulas and Chart.js for graphs), a Flask backend, and PostgreSQL + ChromaDB for storage:

![Architecture](docs/architecture.png)

Data model — students, teachers, per-topic progress, grades, and a complete exercise history:

![Database schema](docs/database_schema.png)

## Tech stack

Python, Flask, SQLAlchemy, PostgreSQL, Google Gemini (google-genai), LangChain, ChromaDB, Pillow, vanilla JS + KaTeX + Chart.js.

## Project structure

```
backend/
  app.py                     # Flask app: routes, auth, AI grading, RAG chat
  baza_date.py               # SQLAlchemy models (Elev, Profesor, Progres, Nota, Istoric)
  exercitii.py               # Procedural exercise generator (26 topic types, 3 difficulty levels)
  creeaza_manuale.py         # Indexes textbook PDFs into ChromaDB (RAG ingestion)
  populeaza_demo.py          # Seeds the DB with a demo class of 24 students
  simulare_bucla_adaptiva.py # Numeric simulation of the adaptive loop (thesis figure)
templates/testare.html       # Single-page frontend
static/                      # Assets + user uploads (ignored by git)
docs/                        # Diagrams and demo GIFs
```

## Running locally

Requirements: Python 3.9+, PostgreSQL, a [Gemini API key](https://aistudio.google.com/apikey).

```bash
# 1. Install dependencies
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt

# 2. Configure environment
cp .env.example .env        # then fill in your values
createdb tutor_db           # PostgreSQL database

# 3. (Optional) Index textbooks for the RAG assistant
#    Place PDFs as manuale/manual_4.pdf ... manuale/manual_8.pdf, then:
python backend/creeaza_manuale.py

# 4. (Optional) Seed a demo class
python backend/populeaza_demo.py

# 5. Run
python backend/app.py       # http://localhost:5001
```

> **Note:** the textbook PDFs and the generated ChromaDB index are not included in this repository for copyright reasons. The app works without them — only the chat assistant's textbook grounding is disabled.

Without PostgreSQL configured, the app automatically falls back to a local SQLite database — handy for a quick look. Set `DEMO_MODE=1` in `.env` to auto-seed demo accounts (`elev` / `profesor`, password `demo1234`).

## Deploying your own instance

The repo includes a `render.yaml` blueprint for [Render](https://render.com)'s free tier. Fork the repo, create a new *Blueprint* in Render pointing at it, and set `GEMINI_API_KEY` and `ADMIN_PASSWORD` when prompted. `DEMO_MODE=1` is preconfigured: the instance uses SQLite and seeds demo accounts on boot, so no external database is needed.

## Key contributions

The thesis reframes educational personalization in Systems Engineering vocabulary: the adaptive algorithm is formulated as a closed-loop control system over per-topic mastery scores. Other contributions include RAG grounded in the official Romanian (MEC) textbooks — absent from commercial platforms — automatic knowledge-gap detection that turns passive exercise history into active teacher alerts, and a unified multimodal evaluation flow (text, photo, whiteboard) through a single processing pipeline. Full details in [Documentatie.pdf](Documentatie.pdf) (Romanian).

## About

Bachelor's thesis (Proiect de Diplomă) — Politehnica University of Bucharest, Faculty of Automatic Control and Computers, Systems Engineering, 2026.
Author: **George-Ionuț Călin**.
