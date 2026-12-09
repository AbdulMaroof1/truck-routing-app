# Weather-Aware Truck Routing

Plans truck routes that balance weather risk, load weight and travel time.

- **Frontend:** React, TypeScript, Vite
- **Backend:** Django, Django REST Framework

## Requirements

- Python 3.13
- Node.js 22

## Backend

```bash
cd backend
python -m venv .venv
.venv/Scripts/activate        # Windows
source .venv/bin/activate     # macOS / Linux
pip install -r requirements-dev.txt
cp .env.example .env          # then set DJANGO_SECRET_KEY
python manage.py runserver
```

Health check: `GET http://localhost:8000/api/health/`

Checks:

```bash
ruff check .
black --check .
pytest
```

## Frontend

```bash
cd frontend
npm install
cp .env.example .env.local
npm run dev
```

Checks:

```bash
npm run lint
npm run format:check
npm run build
```
