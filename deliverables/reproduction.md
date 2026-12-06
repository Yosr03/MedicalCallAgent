# Reproduction

Prerequis: Python 3.11, Node.js, npm, modeles et cles API.

Installation sur une nouvelle machine uniquement:
    py -3.11 -m venv .venv
    .venv/Scripts/python.exe -m pip install -r requirements.txt

Backend:
    .venv/Scripts/python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000

Frontend dans un autre terminal:
    cd front
    npm ci
    npm run dev

API: http://127.0.0.1:8000/api/health
Interface: http://localhost:5173/appel

Consulter le README pour les modeles, la configuration et SQLite.
Ne jamais publier les cles API.
Ces instructions restent a valider sur une installation propre.
