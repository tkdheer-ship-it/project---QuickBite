# QuickBite – Backend Project Specification

## 1. Tech Stack

| Layer                 | Technology            |
| --------------------- | --------------------- |
| Backend               | Python, FastAPI       |
| ORM                   | SQLAlchemy            |
| Database              | PostgreSQL (Supabase) |
| Authentication        | JWT                   |
| Password Hashing      | bcrypt                |
| Validation            | Pydantic              |
| Environment Variables | python-dotenv         |

---

## 2. Backend Architecture

Follow a layered architecture. Keep business logic separate from API routes.

- `main.py` → Application entry point and CORS configuration.
- `Routes` → API endpoints and HTTP responses.
- `Dependencies` → Authentication, authorization and security.
- `Validation` → Pydantic schemas for request and response validation.
- `Business Rules` → Services containing application logic.
- `Database` → SQLAlchemy models and database sessions.

### Backend Folder Structure

```text
backend/
│
├── app/
│   ├── main.py
│   │
│   ├── core/
│   │   ├── config.py
│   │   └── security.py
│   │
│   ├── db/
│   │   ├── session.py
│   │   └── seed.py
│   │
│   ├── models/
│   │   ├── enums.py
│   │   ├── user.py
│   │   ├── restaurant.py
│   │   ├── menu_item.py
│   │   ├── order.py
│   │   ├── review.py
│   │   ├── payment.py
│   │   └── reminder.py
│   │
│   ├── schemas/
│   │   ├── common.py
│   │   ├── user.py
│   │   ├── restaurant.py
│   │   ├── menu_item.py
│   │   ├── order.py
│   │   ├── dashboard.py
│   │   ├── review.py
│   │   └── payment.py
│   │
│   ├── api/
│   │   ├── deps.py
│   │   └── routes/
│   │       ├── health.py
│   │       ├── auth.py
│   │       ├── restaurants.py
│   │       ├── menu.py
│   │       ├── orders.py
│   │       ├── owner.py
│   │       ├── delivery.py
│   │       └── reviews.py
│   │
│   ├── services/
│   │   ├── order_service.py
│   │   ├── reminder_service.py
│   │   ├── payment_service.py
│   │   └── menu_service.py
│   │
│   └── utils/
│       └── pagination.py
│
├── .env
├── .env.example
├── .gitignore
└── requirements.txt
```

---

## 3. Environment Configuration

The `.env` file stores private configuration.

```env
DATABASE_URL=your_supabase_postgresql_url
JWT_SECRET_KEY=your_secret_key
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
GEMINI_API_KEY=your_gemini_api_key
```

Requirements:

- Never commit `.env` to GitHub.
- Add `.env` to `.gitignore`.
- Keep `.env.example` with placeholder values.
- Read environment variables through `core/config.py`.

---

# 4. Database Models

## A. Users

Store customer, restaurant owner and delivery partner information.

| Field             | Type / Rule               |
| ----------------- | ------------------------- |
| id                | Primary Key               |
| email             | Unique, required          |
| password_hash     | Bcrypt hashed password    |
| full_name         | Required                  |
| role              | CUSTOMER, OWNER, DELIVERY |
| restaurant_id     | Nullable FK → restaurants |
| profile_image_url | Nullable HTTPS URL        |
| created_at        | Timestamp                 |

Rules:

- Public registration is allowed only for CUSTOMER.
- OWNER and DELIVERY accounts are created by authorized setup/admin processes.
- Passwords must never be stored as plain text.
- A restaurant owner can access only their own restaurant's data.

## B. Restaurants

| Field         | Type / Rule |
| ------------- | ----------- |
| id            | Primary Key |
| name          | Required    |
| address_text  | Required    |
| is_active     | Boolean     |
| owner_user_id | FK → users  |

### Initial Restaurant Seed Data

| Restaurant ID | Restaurant Name | Rating | Location      |
| ------------- | --------------- | -----: | ------------- |
| R001          | Dosa District   |    4.5 | Campus Market |
| R002          | Pizza Hut       |    4.3 | Main Road     |

Descriptions:

- **Dosa District:** Fresh dosas, idlis and authentic South Indian favourites.
- **Pizza Hut:** Freshly baked pizzas with delicious toppings.

Keep restaurant IDs unchanged because existing menu links and frontend references depend on them.

## C. Menu Items

| Field         | Type / Rule             |
| ------------- | ----------------------- |
| id            | Primary Key             |
| restaurant_id | FK → restaurants        |
| name          | Required                |
| description   | Text                    |
| price_inr     | Numeric, greater than 0 |
| is_available  | Boolean                 |
| image_url     | Image URL               |
| created_at    | Timestamp               |

### Initial Menu Seed Data

| Restaurant    | Menu Item        | Price |
| ------------- | ---------------- | ----: |
| Dosa District | Masala Dosa      |  ₹150 |
| Dosa District | Idli Sambar      |  ₹100 |
| Dosa District | Plain Dosa       |  ₹110 |
| Pizza Hut     | Margherita Pizza |  ₹249 |

These are the updated sample prices for QuickBite.

Rules:

- The backend is the source of truth for all menu prices.
- Never trust prices sent by the frontend.
- Validate that price is greater than zero.
- Owners can add new menu items.
- Owners can edit menu names, descriptions, prices and images.
- Owners can mark menu items unavailable using `is_available = false`.
- Owners must be able to make previously unavailable items available again.
- Do not permanently delete menu items when they become unavailable.
- Customers can view and order only available menu items.

## D. Orders

| Field                 | Type / Rule         |
| --------------------- | ------------------- |
| id                    | Primary Key         |
| customer_id           | FK → users          |
| restaurant_id         | FK → restaurants    |
| delivery_partner_id   | Nullable FK → users |
| status                | Order status enum   |
| delivery_address_text | Required            |
| notes                 | Nullable            |
| subtotal_inr          | Computed by server  |
| payment_status        | Payment status enum |
| return_status         | Return status enum  |
| return_reason         | Nullable            |
| return_admin_note     | Nullable            |
| placed_at             | Timestamp           |
| updated_at            | Timestamp           |

### Supported Order Status

```text
PLACED
ACCEPTED
PREPARING
READY
ASSIGNED
OUT_FOR_DELIVERY
DELIVERED
CANCELLED
```

### Supported Payment Status

```text
mock_paid
refund_pending
refunded
```

### Supported Return Status

```text
none
requested
approved
rejected
```

Rules:

- Calculate subtotal on the backend using database menu prices.
- Do not accept the final order amount from the frontend.
- Reject orders containing unavailable menu items.
- Validate restaurant ownership and user permissions.
- One order can contain items from only one restaurant.
- Store the order total and item price snapshots.
- Update `updated_at` whenever the order changes.

## E. Order Items

| Field               | Type / Rule      |
| ------------------- | ---------------- |
| id                  | Primary Key      |
| order_id            | FK → orders      |
| menu_item_id        | FK → menu_items  |
| item_name_snapshot  | Required         |
| unit_price_snapshot | Required         |
| quantity            | Positive integer |

Rules:

- Save the menu item name at the time of ordering.
- Save the unit price at the time of ordering.
- Future menu changes must not affect previous orders.
- Quantity must be greater than zero.

## F. Reviews

| Field       | Type / Rule        |
| ----------- | ------------------ |
| id          | Primary Key        |
| order_id    | Unique FK → orders |
| customer_id | FK → users         |
| rating      | Required           |
| comment     | Text               |
| created_at  | Timestamp          |

Rules:

- Only the customer who placed the order can review it.
- Only DELIVERED orders can be reviewed.
- One customer can submit only one review per order.
- Validate rating within the permitted range of 1–5.

## G. Payment Ledger

| Field              | Type / Rule       |
| ------------------ | ----------------- |
| id                 | Primary Key       |
| order_id           | FK → orders       |
| entry_type         | Ledger entry type |
| amount_inr         | Numeric           |
| note               | Nullable          |
| created_by_user_id | FK → users        |
| created_at         | Timestamp         |

### Supported Ledger Entry Types

```text
mock_charge
refund_credit
```

Rules:

- Use the ledger to record dummy payments and refunds.
- Do not integrate a real payment gateway.
- Keep payment and refund records for transaction history.
- Do not silently delete ledger entries.

## H. Admin Reminder Log

| Field         | Type / Rule      |
| ------------- | ---------------- |
| id            | Primary Key      |
| order_id      | FK → orders      |
| restaurant_id | FK → restaurants |
| message       | Required         |
| created_at    | Timestamp        |

Purpose:

- Store order-related reminders.
- Track relevant reminders for restaurant owners/admin processes.

---

# 5. Order Status Transitions

Only the responsible role can perform a valid status transition.

| Current Status   | Next Status      | Responsible Role          |
| ---------------- | ---------------- | ------------------------- |
| PLACED           | ACCEPTED         | Restaurant Owner          |
| PLACED           | CANCELLED        | Customer                  |
| ACCEPTED         | PREPARING        | Restaurant Owner          |
| ACCEPTED         | CANCELLED        | Restaurant Owner          |
| PREPARING        | READY            | Restaurant Owner          |
| PREPARING        | CANCELLED        | Restaurant Owner          |
| READY            | ASSIGNED         | Restaurant Owner          |
| READY            | CANCELLED        | Restaurant Owner          |
| ASSIGNED         | OUT_FOR_DELIVERY | Assigned Delivery Partner |
| ASSIGNED         | CANCELLED        | Restaurant Owner          |
| OUT_FOR_DELIVERY | DELIVERED        | Assigned Delivery Partner |

Rules:

- Validate every transition on the backend.
- Reject invalid transitions with an appropriate HTTP error.
- Delivery partners can update only orders assigned to them.
- Restaurant owners can update only orders belonging to their restaurant.
- Customers can cancel only their own PLACED orders.
- No user can bypass role or ownership validation.

---

# 6. Authentication and Authorization

Use JWT authentication.

### Login Flow

```text
User enters email and password
          |
          v
Backend verifies credentials
          |
          v
Backend generates JWT
          |
          v
Frontend receives access_token and user details
          |
          v
Frontend stores token
          |
          v
Every protected API request sends:

Authorization: Bearer <access_token>
```

Requirements:

- Use bcrypt password hashing.
- JWT expiry: 30 minutes.
- Validate JWT on protected routes.
- Use dependencies for current-user authentication.
- Enforce CUSTOMER, OWNER and DELIVERY role permissions.
- Never trust role values supplied by the frontend.

---

# 7. API Routes

### Authentication

```text
POST /auth/register
POST /auth/login
GET  /auth/me
```

### Health

```text
GET /health
```

### Restaurants

```text
GET  /restaurants
GET  /restaurants/{restaurant_id}
```

### Menu

```text
GET    /restaurants/{restaurant_id}/menu
GET    /menu/{menu_item_id}
POST   /owner/menu
PUT    /owner/menu/{menu_item_id}
PATCH  /owner/menu/{menu_item_id}/availability
```

The availability endpoint must allow owners to switch between available and unavailable.

### Orders

```text
POST  /orders
GET   /orders
GET   /orders/{order_id}
PATCH /orders/{order_id}/status
POST  /orders/{order_id}/cancel
```

### Restaurant Owner

```text
GET   /owner/dashboard
GET   /owner/orders
GET   /owner/menu
PATCH /owner/orders/{order_id}/status
```

### Delivery Partner

```text
GET   /delivery/dashboard
GET   /delivery/orders
PATCH /delivery/orders/{order_id}/status
```

### Reviews

```text
POST /orders/{order_id}/review
GET  /restaurants/{restaurant_id}/reviews
```

### Payments and Returns

```text
GET  /orders/{order_id}/payment
POST /orders/{order_id}/return-request
GET  /owner/returns
PATCH /owner/returns/{order_id}
```

These routes must enforce authentication, role checks and order ownership.

---

# 8. Pagination

All list APIs should support pagination.

### Request Example

```text
GET /restaurants?page=1&limit=10
```

### Response Format

```json
{
  "items": [],
  "total": 21,
  "page": 1,
  "limit": 10,
  "pages": 3
}
```

Rules:

- Default page = 1.
- Default limit = 10.
- Page and limit must be positive.
- Set a reasonable maximum limit.
- Return consistent pagination responses.

---

# 9. Error Handling

Use consistent JSON error responses.

```json
{
  "details": "Error message"
}
```

Use appropriate HTTP status codes:

| Status Code | Meaning                          |
| ----------- | -------------------------------- |
| 200         | Successful request               |
| 201         | Resource created                 |
| 400         | Invalid request or business rule |
| 401         | Unauthorized                     |
| 403         | Forbidden                        |
| 404         | Resource not found               |
| 409         | Conflict                         |
| 422         | Validation error                 |
| 500         | Internal server error            |

Never expose passwords, JWT secrets, database credentials or internal stack traces in API responses.

---

# 10. Database and Business Rules

1. Use SQLAlchemy models for database operations.
2. Use PostgreSQL hosted on Supabase.
3. Use foreign keys and appropriate database constraints.
4. Keep database operations inside the database/session layer.
5. Keep business logic inside services.
6. Use Pydantic schemas for request and response validation.
7. Use database transactions for order creation and payment ledger updates.
8. Calculate prices and totals on the server.
9. Preserve historical order item snapshots.
10. Validate user roles and resource ownership on every protected operation.
11. Do not allow customers to modify restaurant menu data.
12. Do not allow owners to access another restaurant's data.

---

# 11. Seed Data

The seed script should create initial development data.

### Restaurants

```text
R001 - Dosa District
R002 - Pizza Hut
```

### Initial Menu

```text
Dosa District:
Masala Dosa       ₹150
Idli Sambar       ₹100
Plain Dosa        ₹110

Pizza Hut:
Margherita Pizza  ₹249
```

Requirements:

- Use consistent restaurant and menu IDs if the existing frontend depends on them.
- Avoid creating duplicate seed records when running the seed script multiple times.
- Use development/test accounts only.
- Never seed real customer passwords in plain text.

---

# 12. Backend Development Priority

Build and test in this order:

1. Project setup and configuration.
2. Database connection to Supabase PostgreSQL.
3. SQLAlchemy models and relationships.
4. Database table creation/migrations.
5. Authentication and JWT security.
6. Pydantic schemas and validation.
7. Restaurant and menu APIs.
8. Menu availability management.
9. Order creation and server-side price calculation.
10. Order status transitions.
11. Owner dashboard APIs.
12. Delivery partner APIs.
13. Dummy payment ledger and return handling.
14. Reviews.
15. Pagination and error handling.
16. Seed data and API testing.
17. Connect all frontend pages to the backend.

**Final requirement:** Build the backend according to this specification while preserving existing QuickBite frontend functionality. The backend must be the source of truth for authentication, authorization, menu prices, order totals, order status and payment records.
