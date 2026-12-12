# QuickBite

restaurant ordering with customer, kitchen, and delivery dashboards.

## Tech stacks

- Frontend: HTML, CSS, Vanilla JavaScript
- Backend: Python, FastAPI
- ORM: SQLAlchemy
- Database: PostgreSQL (Supabase)
- AI Integration: Gemini API
- Frontend Deployment: Vercel
- Backend Deployment: Render

## Live URLs

- Frontend (Vercel): https://project-quickbite-frontend.vercel.app
- API (Render): https://project-quickbite.onrender.com
- Database: Supabase project (private)

## Demo accounts

| Role | Email | Password |
| :--- | :--- | :--- |
| Customer | customer@quickbite.com | 123456 |
| Owner    | dosa@quickbite.com     | 123456 |
| Partner  | delivery@quickbite.com | 123456 |

## Local setup

### Backend

```bash
cd backend && python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env # fill DATABASE_URL, JWT_SECRET, GEMINI_API_KEY
uvicorn app.main:app --reload
```

### Frontend

- `cd frontend && npx serve .` # or `python -m http.server` OR
- open the `index.html` in live server. Set `API_BASE_URL` to `http://127.0.0.1:8000`

## Environment variables

### Render

- `DATABASE_URL` (Supabase)
- `JWT_SECRET`
- `JWT_ALGORITHM`
- `JWT_EXPIRE_MINUTES`
- `GEMINI_API_KEY`
- `CORS_ORIGINS=https://vercel.app`
- `GEMINI_API_KEY=API_KEY`
- `GEMINI_MODEL=gemini-2.5-flash`
- `AI_REQUESTS_PER_HOUR=60`

### API Documents

- https://project-quickbite.onrender.com/docs

## Features

- JWT RBAC (customer / restaurant_owner / delivery_partner)
- Order lifecycle + dummy payment ledger
- Return/refund owner approval
- Menu CRUD, stats, developer partner assign
