# QuickBite Frontend

HTML, CSS and vanilla JavaScript frontend for the QuickBite FastAPI backend.
The interface uses a QuickBite violet, orange and warm-cream design system.

## Run locally
Because this project uses JavaScript modules, run it through a local static server (not by opening index.html directly).

### Option 1: VS Code
1. Open this `QuickBite` folder in VS Code.
2. Install the Live Server extension if needed.
3. Right-click `index.html` and choose **Open with Live Server**.

### Option 2: Python
From this folder run `python -m http.server 5500` and open `http://localhost:5500`.
FastAPI should run separately at `http://127.0.0.1:8000`. The API URL can be
overridden before loading the page with `localStorage.setItem("quickbite-api-url", "https://your-api.example")`.

## Demo logins
Password for all demo accounts: `123456`

- Customer: customer@quickbite.com
- Dosa Hut owner: dosa@quickbite.com
- Pizza Hut owner: pizza@quickbite.com
- Delivery partner: delivery@quickbite.com

## Notes
- Authentication tokens and profile data, plus the one-restaurant shopping cart, are stored in browser localStorage. Restaurant, menu, order, payment, and review data are fetched from FastAPI.
- Checkout uses the backend's dummy payment flow; the backend calculates the final price.
- Public signup is customer-only. Owner and delivery accounts must come from the backend seed data.
- CORS allows the common local frontend ports (5500, 5501, 5173) by default. If `CORS_ORIGINS` is set in the backend environment, include the frontend's exact origin there and restart FastAPI.
- Owners can select delivery partners from the backend's owner-authorized partner list.
- Customers can change an address only while an order is `PLACED`; order details refresh status automatically while active and offer a manual refresh.
- Customers can request an AI order summary or ask a question about their order history from the dashboard. Configure `GEMINI_API_KEY` in the backend environment; requests are limited to 10 per customer per hour by default (`AI_REQUESTS_PER_HOUR`).
- Menu and restaurant photography may use remote image URLs; there are no bundled image assets.
