import { api } from "../api.js";
import { getCurrentUser, renderNavbar } from "../auth.js";
import { formatCurrency, formatTime, escapeHtml, badge } from "../helper.js";
renderNavbar();
const user = getCurrentUser();
if (!user || user.role !== "customer") location.href = "login.html";
document
  .getElementById("customer-name")
  ?.replaceChildren(document.createTextNode(user.name));
let orders = [];
let ordersLoadError = null;
try {
  orders = await api.orders.getOrdersForCustomer(user.id);
} catch (error) {
  ordersLoadError = error.message;
}
document.getElementById("total-orders").textContent = orders.length;
document.getElementById("total-spent").textContent = formatCurrency(
  orders.reduce((s, o) => s + (o.payment_status === "mock_paid" ? o.total : 0), 0),
);
document.getElementById("delivered-orders").textContent = orders.filter(
  (o) => o.status === "DELIVERED",
).length;
const root = document.getElementById("orders-list");
root.innerHTML =
  (ordersLoadError
    ? `<div class="alert alert-error">${escapeHtml(ordersLoadError)}</div>`
    : orders
    .map(
      (o) =>
        `<article class="order-card"><div class="row-between"><h3>Order ${escapeHtml(o.id)}</h3>${badge(o.status)}</div><p>${formatCurrency(o.total)} · ${formatTime(o.created_at)}</p><a class="btn btn-secondary" href="order.html?id=${o.id}">View details</a></article>`,
    )
    .join("") || `<div class="empty">You have not placed any orders yet.</div>`);

const question = document.getElementById("ai-question");
const status = document.getElementById("ai-status");
const answer = document.getElementById("ai-answer");
async function requestInsights(promptType) {
  const summaryButton = document.getElementById("ai-summary");
  const insightsButton = document.getElementById("ai-insights");
  summaryButton.disabled = true;
  insightsButton.disabled = true;
  status.textContent = "Thinking about your order history…";
  answer.hidden = true;
  try {
    const result = await api.orders.getAIOrderInsights(promptType, question.value.trim() || null);
    answer.textContent = result.answer;
    answer.hidden = false;
    status.textContent = `Based on ${result.orders_considered} order${result.orders_considered === 1 ? "" : "s"}.`;
  } catch (error) {
    status.textContent = error.message;
    status.classList.add("alert", "alert-error");
  } finally {
    summaryButton.disabled = false;
    insightsButton.disabled = false;
  }
}
document.getElementById("ai-summary").addEventListener("click", () => requestInsights("summary"));
document.getElementById("ai-insights").addEventListener("click", () => requestInsights("insights"));
