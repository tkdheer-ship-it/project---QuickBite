# QuickBite Backend

FastAPI backend for QuickBite following [backend-plan.md](./backend-plan.md).
The API uses synchronous SQLAlchemy sessions with Supabase PostgreSQL via `psycopg`.

## Configure Supabase Connection

1. Copy `.env.example` to `.env`:
   ```powershell
   Copy-Item .env.example .env
   ```
2. Set `DATABASE_URL` in `.env` to your Supabase PostgreSQL connection string (direct or pooler URL with `sslmode=require`).
3. Generate and set a private `JWT_SECRET_KEY` with at least 32 bytes.
4. Set `GEMINI_API_KEY` to enable customer order summaries and insights. Without it, the AI endpoint returns `503` with a setup message; other QuickBite features continue to work.
5. Keep `.env` local; it is ignored by Git.

> Without `.env` / `DATABASE_URL`, the API can start, but `/health` and database-backed routes return `503`.

## Install, Initialize DB, Seed, and Run

From this `backend` directory in PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m app.db.init_db
python -m app.db.seed
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000/docs` for Swagger UI and
`http://127.0.0.1:8000/health` to verify the Supabase database connection.

Public registration creates `CUSTOMER` accounts only. `OWNER` and `DELIVERY`
accounts must be provisioned by a trusted setup process. For local development,
the seed script can create one development owner and delivery account from
`SEED_OWNER_EMAIL` / `SEED_OWNER_PASSWORD` and
`SEED_DELIVERY_EMAIL` / `SEED_DELIVERY_PASSWORD`.

## Implemented API Modules

- **Health**: `GET /health`
- **Auth**: `POST /auth/register`, `POST /auth/login`, `GET /auth/me`
- **Restaurants & Menu**: `GET /restaurants`, `GET /restaurants/{restaurant_id}`, `GET /restaurants/{restaurant_id}/menu`, `GET /menu/{menu_item_id}`, `POST /owner/menu`, `PUT /owner/menu/{menu_item_id}`, `PATCH /owner/menu/{menu_item_id}/availability`
- **Orders & State Transitions**: `POST /orders`, `GET /orders`, `GET /orders/{order_id}`, `PATCH /orders/{order_id}/status`, `POST /orders/{order_id}/cancel`, `PATCH /orders/{order_id}/address` (customer, while `PLACED`)
- **Owner & Delivery**: `GET /owner/dashboard`, `GET /owner/orders`, `GET /owner/menu`, `GET /owner/delivery-partners`, `PATCH /owner/orders/{order_id}/status`, `GET /delivery/dashboard`, `GET /delivery/orders`, `PATCH /delivery/orders/{order_id}/status`
- **Payments, Returns & Reviews**: `GET /orders/{order_id}/payment`, `POST /orders/{order_id}/return-request`, `GET /owner/returns`, `POST /restaurant/orders/{order_id}/return-decision`, `PATCH /owner/returns/{order_id}` (legacy), `POST /orders/{order_id}/review`, `GET /restaurants/{restaurant_id}/reviews`
- **Customer AI**: `POST /ai/orders/insights` (Gemini-powered summaries and order-history questions; authenticated customer only, limited by `AI_REQUESTS_PER_HOUR`, default 10 per hour)

When a restaurant owner approves a return, the payment moves to `refund_pending`; rejected requests leave the original dummy charge unchanged. Customer insights use only the authenticated customer's own order history.
