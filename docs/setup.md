# Setup and Run

## Quick Start Without Docker
```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
cp .env.example .env
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Then open `http://localhost:8000/docs`.

## Docker Mode
```bash
docker compose up --build
```
Docker mode enables PostgreSQL, Redis, and Jaeger.

## Codespaces
Use the same quick-start commands in a GitHub Codespace. Open forwarded port `8000` and visit `/docs`.
