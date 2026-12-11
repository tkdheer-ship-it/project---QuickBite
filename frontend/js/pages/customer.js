import { api } from "../api.js";
import { getCurrentUser, renderNavbar } from "../auth.js";
import { formatCurrency, formatTime, escapeHtml, badge } from "../helper.js";
renderNavbar();
const user = getCurrentUser();
if (!user || user.role !== "customer") location.href = "login.html";
document
  .getElementById("customer-name")
  ?.replaceChildren(document.createTextNode(user.name));
const orders = await api.orders.getOrdersForCustomer(user.id);
document.getElementById("total-orders").textContent = orders.length;
document.getElementById("total-spent").textContent = formatCurrency(
  orders.reduce((s, o) => s + (o.payment_status === "mock_paid" ? o.total : 0), 0),
);
document.getElementById("delivered-orders").textContent = orders.filter(
  (o) => o.status === "DELIVERED",
).length;
const root = document.getElementById("orders-list");
root.innerHTML =
  orders
    .map(
      (o) =>
        `<article class="order-card"><div class="row-between"><h3>Order ${escapeHtml(o.id)}</h3>${badge(o.status)}</div><p>${formatCurrency(o.total)} · ${formatTime(o.created_at)}</p><a class="btn btn-secondary" href="order.html?id=${o.id}">View details</a></article>`,
    )
    .join("") || `<div class="empty">You have not placed any orders yet.</div>`;
