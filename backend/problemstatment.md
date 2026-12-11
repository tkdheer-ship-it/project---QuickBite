Q: 1

# Capstone Project: QuickBite — Restaurant Ordering and Delivery Platform

## 1. Problem Statement

Develop a full-stack restaurant ordering and delivery application named **QuickBite**.

The application should allow customers to browse restaurant menus, place food orders, make dummy payments, track order statuses, submit reviews and request returns or refunds after delivery.

Restaurant owners should be able to manage their restaurant menus, process incoming orders, assign delivery partners and approve or reject customer return/refund requests.

Delivery partners should be able to view their assigned orders and update their delivery status.

The application must support three primary user roles: Customer, Restaurant Owner and Delivery Partner. Each role should have access to its own dashboard and functionalities.

The application must use REST APIs for frontend-backend communication and enforce role-based access control on the backend.

### Project boundaries

The following are not required:

- Real payment gateway integration, UPI or payment webhooks.
- Maps, GPS or live location tracking.
- WebSockets or push notifications.
- File uploads.
- Multi-restaurant cart.
- Automatic delivery partner assignment.
- Embeddings or vector databases.

---

## 2. Technology Stack

| Layer               | Technology                    |
| :------------------ | :---------------------------- |
| Frontend            | HTML, CSS, Vanilla JavaScript |
| Backend             | Python, FastAPI               |
| ORM                 | SQLAlchemy                    |
| Database            | PostgreSQL (Supabase)         |
| AI Integration      | Gemini API                    |
| Frontend Deployment | Vercel                        |
| Backend Deployment  | Render                        |

---

## 3. User Roles and Functional Requirements

### A. Customer

Customers should be able to:

1. Register and log in to the application.
2. Browse available restaurants and their menus.
3. View dish details, descriptions, prices and availability.
4. Add dishes to their cart and place an order from one restaurant at a time.
5. Complete checkout using a dummy payment mechanism.
6. View their order history and individual order details.
7. Track the current status of their orders.
8. Update the delivery address while the order is in `PLACED` status.
9. Cancel an order while it is in `PLACED` status.
10. Submit a food review after an order has been delivered.
11. Request a return/refund after an order has been delivered.
12. View the status of their return/refund requests.
13. Generate order summaries and insights using the AI functionality.

Customers must be able to access only their own orders and reviews.

### B. Restaurant Owner

Restaurant owners should be able to:

1. Log in to their account.
2. Manage their restaurant menu.
3. Add new dishes with details such as name, description, price and image URL.
4. Update existing dish details and prices.
5. Mark dishes as available or unavailable.
6. View incoming orders for their restaurant.
7. Accept incoming orders.
8. Update order statuses as the food is being prepared.
9. Mark orders as ready for delivery.
10. Assign delivery partners to ready orders.
11. Cancel eligible orders before they reach `OUT_FOR_DELIVERY`.
12. View customer return/refund requests.
13. Approve or reject return/refund requests.
14. View order statistics and pending reminders.

Restaurant owners must only be able to manage their own restaurant's menu and orders.

### C. Delivery Partner

Delivery partners should be able to:

1. Log in to their account.
2. View orders assigned to them.
3. View relevant order and delivery details.
4. Mark an assigned order as `OUT_FOR_DELIVERY`.
5. Mark an order as `DELIVERED`.

Delivery partners must only be able to access and update orders assigned to their accounts.

---

## 4. Authentication and Authorization

Implement authentication using JWT.

The application must provide the following authentication APIs:

- `POST /auth/register`
- `POST /auth/login`
- `GET /auth/me`

Registration must be available publicly for customers only. Restaurant owners and delivery partners should be created through the seed data.

On successful login, return a JWT access token along with the user's role. For restaurant owners, also return the associated `restaurant_id`.

The frontend should store the authentication token and role in `localStorage` and send the token with every authenticated API request using:

`Authorization: Bearer <token>`

The backend must verify user roles and ownership before allowing access to protected resources.

Hiding UI elements based on user roles is not sufficient. All authorization checks must happen on the backend.

---

## 5. Database Requirements

Design and implement the database using SQLAlchemy and PostgreSQL.

The application should contain the following main tables:

### Users

Store user information such as:

- `id`
- `email` (unique)
- `password_hash`
- `full_name`
- `role`
- `restaurant_id` (nullable)
- `profile_image_url` (nullable HTTPS URL)
- `created_at`

### Restaurants

Store:

- `id`
- `name`
- `address_text`
- `is_active`
- `owner_user_id`

### Menu Items

Store:

- `id`
- `restaurant_id`
- `name`
- `description`
- `price_inr`
- `is_available`
- `image_url`
- `created_at`

Unavailable menu items should be marked using `is_available = false` instead of permanently deleting them. Restaurant owners must also be able to mark previously unavailable items as available again.

### Orders

Store:

- `id`
- `customer_id`
- `restaurant_id`
- `delivery_partner_id` (nullable)
- `status`
- `delivery_address_text`
- `notes` (nullable)
- `subtotal_inr`
- `payment_status`
- `return_status`
- `return_reason` (nullable)
- `return_admin_note` (nullable)
- `placed_at`
- `updated_at`

Supported `payment_status` values:

- `mock_paid`
- `refund_pending`
- `refunded`
  Supported `return_status` values:
- `none` (default)
- `requested`
- `approved`
- `rejected`

### Order Items

Store:

- `id`
- `order_id`
- `menu_item_id`
- `item_name_snapshot`
- `unit_price_snapshot`
- `quantity`

The order item name and price must be stored as snapshots so that future menu changes do not affect previous orders.

### Reviews

Store:

- `id`
- `order_id` (unique)
- `customer_id`
- `rating`
- `comment`
- `created_at`

A customer should be allowed to submit only one review per order.

### Payment Ledger

Store:

- `id`
- `order_id`
- `entry_type`
- `amount_inr`
- `note`
- `created_by_user_id`
- `created_at`

Use the ledger to maintain records of dummy payments and refunds.

Supported ledger entry types:

- `mock_charge`
- `refund_credit`

### Admin Reminder Log

Store:

- `id`
- `order_id`

Establish appropriate primary keys, foreign keys and relationships between the tables.

---

## 6. Order Lifecycle and Business Rules

The application must maintain a defined order lifecycle. The backend must validate every status transition.

Use the following order statuses:

`PLACED`, `ACCEPTED`, `PREPARING`, `READY`, `ASSIGNED`, `OUT_FOR_DELIVERY`, `DELIVERED`, `CANCELLED`.

### Valid Order Transitions

| Current Status     | Next Status        | Responsible Role          |
| :----------------- | :----------------- | :------------------------ |
| `PLACED`           | `ACCEPTED`         | Restaurant Owner          |
| `PLACED`           | `CANCELLED`        | Customer                  |
| `ACCEPTED`         | `PREPARING`        | Restaurant Owner          |
| `ACCEPTED`         | `CANCELLED`        | Restaurant Owner          |
| `PREPARING`        | `READY`            | Restaurant Owner          |
| `PREPARING`        | `CANCELLED`        | Restaurant Owner          |
| `READY`            | `ASSIGNED`         | Restaurant Owner          |
| `READY`            | `CANCELLED`        | Restaurant Owner          |
| `ASSIGNED`         | `OUT_FOR_DELIVERY` | Assigned Delivery Partner |
| `ASSIGNED`         | `CANCELLED`        | Restaurant Owner          |
| `OUT_FOR_DELIVERY` | `DELIVERED`        | Assigned Delivery Partner |

Business rules:

- Customers can cancel orders only while they are in `PLACED` status.
- Restaurant owners can cancel orders after accepting them, provided they have not reached `OUT_FOR_DELIVERY`.
- Delivery partners can update only their assigned orders.
- Orders in `OUT_FOR_DELIVERY` or `DELIVERED` cannot be cancelled.
- Delivered orders cannot have their order items modified.
- Invalid status transitions must return `HTTP 409 Conflict`.
- `CANCELLED` is a terminal status.

The backend should use a common validation function, such as `assert_order_transition(order, new_status, role)`, to enforce these rules.

### Order Placement Rules

When a customer places an order, the backend must validate the following:

1. The cart must not be empty.
2. All dishes in the order must belong to the same restaurant.
3. All selected dishes must be available.
4. The order subtotal must be calculated on the backend using the current menu prices, not a subtotal supplied by the frontend.

---

## 7. Dummy Payment and Refund Management

### Dummy Payment

Real payment gateway integration is not required.

When an order is successfully placed:

1. Create the order and its order items.
2. Calculate and store the order subtotal using current menu prices.
3. Set `payment_status = mock_paid`.
4. Insert a payment ledger entry with `entry_type = mock_charge`.
5. Store the order subtotal as the ledger amount.

The ledger entry should contain the note:

`Dummy payment - no gateway`

### Customer Return Request

Customers can request a return only after an order reaches `DELIVERED`.

Implement:

`POST /orders/{id}/return-request`

Request body:

`{ "reason": "Reason for requesting a return" }`

Rules:

- The customer must own the order.
- The order must be in `DELIVERED` status.
- Only one return request is permitted per order.
- Store the reason in `orders.return_reason`.
- Set `return_status = requested`.

### Restaurant Owner Return Decision

Implement:

`POST /restaurant/orders/{id}/return-decision`

Request body:

`{ "decision": "approve", "admin_note": "Decision details" }`

The owner can approve or reject the request.

Rules:

- Only the restaurant owner associated with the order can make the decision.
- The order must have `return_status = requested`.
- A repeated decision request must return `HTTP 409 Conflict`.
- Save the decision note in `orders.return_admin_note`.

When approved:

1. Set `return_status = approved`.
2. Set `payment_status = refund_pending`.
