# QuickBite Backend & Integration Notes

## 1. Setup

- Backend runs with **FastAPI + SQLAlchemy + Supabase PostgreSQL** on port `8000`.
- Environment configuration is stored in `backend/.env` (`DATABASE_URL`, `JWT_SECRET_KEY`, `JWT_ALGORITHM`, `ACCESS_TOKEN_EXPIRE_MINUTES`, `CORS_ORIGINS`, `GEMINI_API_KEY`).
- **AI Functionality:** Generate order summaries and insights using AI (`GEMINI_API_KEY`).

---

## 2. Frontend API Layer (`api.js`)

- Centralize API calls using `fetch(...)` in `frontend/js/api.js`:
  - Base URL configuration & request helper (`apiFetch`)
  - Automatically attach `Authorization: Bearer <token>` header
  - Parse JSON responses and handle HTTP/validation errors consistently
- **Rule:** Frontend **never** owns business logic (prices, order totals, role checks, status transitions, and payment records are always enforced by the backend).

---

## 3. JWT Authentication Flow

### Basic Login & Request Flow

1. User logs in with email/username and password.
2. Server verifies credentials and returns `{ access_token, user }`.
3. Client stores token, user, and role (e.g., in `localStorage`).
4. Every protected API call attaches:

```http
Authorization: Bearer <access_token>
```

### Example Expiry Timeline (30-Minute Access Token)

- `0 min` → API request with token → **200 OK (Success)**
- `20 min` → API request with token → **200 OK (Success)**
- `35 min` → API request with token → **401 Unauthorized (Expired)**
- On `401`:
  - Call `/refresh` to get a new access token, **or**
  - Log out and clear stored credentials/tokens from client storage.

---

## 4. Access Token & Refresh Token Flow

| Token         | Lifetime | Purpose                                                      |
| ------------- | -------- | ------------------------------------------------------------ |
| Access Token  | `15 min` (short-lived) | Attached to every protected API request for authorization.   |
| Refresh Token | `2 days` (long-lived)  | Used to request a new access token when the access token expires. |

### Refresh Lifecycle

1. **Login:** Client sends username/email and password.
2. **Issue Tokens:** Server verifies credentials and returns an `access_token` and `refresh_token`.
3. **API Requests:** Client attaches `access_token` to every API request; server verifies it and returns the response.
4. **Access Token Expires:** After `15 min`, requests fail with `401 Unauthorized`.
5. **Refresh:** Client calls `/refresh` with the `refresh_token` → server returns a new `access_token`.
6. **Continue:** Client uses the new `access_token` to make API requests. If `/refresh` fails (`401`), log the user out and clear storage.

---

## 5. Client-Side Storage Options

- **`localStorage`**: Persists across browser tabs and restarts; accessible via JavaScript (`localStorage.getItem` / `setItem`).
- **`sessionStorage`**: Cleared when the browser tab/window closes; scoped per tab.
- **`cookies`**: Sent automatically with matching requests; supports `HttpOnly`, `Secure`, and `SameSite` flags (recommended for sensitive tokens like refresh tokens to protect against XSS).
## Local Development Setup (Updated: 11 December 2026)
### Project Location
C:\Users\ACER\Downloads\.QuickBite
### Backend Setup
Open Terminal 1:
cd C:\Users\ACER\Downloads\.QuickBite\backend
Start FastAPI:
python -m uvicorn app.main:app --reload --port 8000
Backend URL: http://127.0.0.1:8000
API Docs: http://127.0.0.1:8000/docs
### Frontend Setup
Open Terminal 2 separately:
cd C:\Users\ACER\Downloads\.QuickBite
Start frontend:
python -m http.server 5500 --directory .\frontend
Frontend URL: http://127.0.0.1:5500
### Important
- Keep both terminals running simultaneously.
- Backend uses port 8000.
- Frontend uses port 5500.
- Do not press Ctrl+C while testing the application.
- Install dependencies if needed:
  python -m pip install -r requirements.txt
- Never save actual passwords, API keys or database secrets in this note.
