import { api } from "../api.js";
import { getCurrentUser, renderNavbar } from "../auth.js";
import { escapeHtml, formatCurrency, formatTime, badge, showMessage } from "../helper.js";

renderNavbar();
const user = getCurrentUser();
const id = new URLSearchParams(location.search).get("id");
const root = document.getElementById("order-details");
let order;
let drawing = false;

async function draw() {
  if (drawing || !id) return;
  drawing = true;
  try {
    order = await api.orders.getOrderById(id);
    if (!order) { root.innerHTML = `<div class="empty">Order not found.</div>`; return; }
    const canView = user && (user.id === order.customer_id || (user.role === "owner" && user.restaurant_id === order.restaurant_id) || (user.role === "delivery" && user.id === order.delivery_partner_id));
    if (!canView) { root.innerHTML = `<div class="empty">You do not have permission to view this order.</div>`; return; }
    const [payment, restaurantReviews] = await Promise.all([
      api.orders.getPayment(id),
      user.role === "customer" && order.status === "DELIVERED" ? api.reviews.getRestaurantReviews(order.restaurant_id) : null,
    ]);
    const hasReviewed = (restaurantReviews?.items || []).some((review) => review.order_id === order.id);
    const timeline = ["PLACED", "ACCEPTED", "PREPARING", "READY", "ASSIGNED", "OUT_FOR_DELIVERY", "DELIVERED"];
    const current = timeline.indexOf(order.status);
    root.innerHTML = `<article class="card"><div class="row-between"><h2>Order ${escapeHtml(order.id)}</h2><div>${badge(order.status)} <button class="btn btn-secondary btn-small" data-action="refresh">Refresh status</button></div></div><p class="muted">Placed: ${formatTime(order.created_at)}</p><h3>Items</h3><ul class="order-items">${order.items.map((i) => `<li>${escapeHtml(i.name)} × ${i.quantity} — ${formatCurrency(i.price * i.quantity)}</li>`).join("")}</ul><div class="table-like"><div class="table-row"><strong>Total</strong><strong>${formatCurrency(order.total)}</strong></div><div class="table-row"><span>Payment status</span>${badge(order.payment_status)}</div><div class="table-row"><span>Return status</span>${badge(order.return_status)}</div><div class="table-row"><span>Delivery address</span><span>${escapeHtml(order.delivery_address)}</span></div></div>${user.role === "customer" && order.status === "PLACED" ? `<form id="address-form"><label for="delivery-address">Update delivery address</label><textarea id="delivery-address" required maxlength="2000">${escapeHtml(order.delivery_address)}</textarea><button class="btn btn-secondary" type="submit">Save address</button></form>` : ""}${order.return_reason ? `<p>Return reason: ${escapeHtml(order.return_reason)}</p>` : ""}${order.return_admin_note ? `<p>Owner decision: ${escapeHtml(order.return_admin_note)}</p>` : ""}<h3>Payment ledger</h3><ul>${payment.ledger_entries.map((entry) => `<li>${escapeHtml(entry.entry_type)} — ${formatCurrency(entry.amount_inr)} (${escapeHtml(entry.note || "")})</li>`).join("") || "<li>No ledger entries.</li>"}</ul><h3>Order progress</h3><div class="timeline">${timeline.map((s, i) => `<span class="${i <= current ? "active" : ""}">${s.replaceAll("_", " ")}</span>`).join("")}</div>${order.status === "CANCELLED" ? `<p>This order was cancelled.</p>` : ""}${user.role === "customer" && order.status === "PLACED" ? `<button class="btn btn-danger" data-action="cancel">Cancel order</button>` : ""}${user.role === "customer" && order.status === "DELIVERED" && order.return_status === "none" ? `<form id="return-form"><label for="return-reason">Return / refund reason</label><textarea id="return-reason" required maxlength="2000"></textarea><button class="btn btn-secondary" type="submit">Request refund</button></form>` : ""}${user.role === "customer" && order.status === "DELIVERED" && !hasReviewed ? `<form id="review-form"><h3>Review this order</h3><label for="rating">Rating (1–5)</label><select id="rating"><option value="5">5</option><option value="4">4</option><option value="3">3</option><option value="2">2</option><option value="1">1</option></select><label for="comment">Comment</label><textarea id="comment" maxlength="2000"></textarea><button class="btn btn-primary" type="submit">Submit review</button></form>` : ""}${hasReviewed ? `<p>Your review for this order has been submitted.</p>` : ""}<div id="message"></div><a href="${user.role === "customer" ? "customer.html" : user.role === "owner" ? "owner.html" : "delivery.html"}" class="btn btn-secondary">Back to dashboard</a></article>`;
    root.querySelector('[data-action="refresh"]')?.addEventListener("click", () => run(draw));
    root.querySelector('[data-action="cancel"]')?.addEventListener("click", () => run(() => api.orders.cancelOrder(id)));
    root.querySelector("#address-form")?.addEventListener("submit", (event) => { event.preventDefault(); run(() => api.orders.updateAddress(id, root.querySelector("#delivery-address").value)); });
    root.querySelector("#return-form")?.addEventListener("submit", (event) => { event.preventDefault(); run(() => api.orders.requestReturn(id, root.querySelector("#return-reason").value)); });
    root.querySelector("#review-form")?.addEventListener("submit", (event) => { event.preventDefault(); run(() => api.orders.submitReview(id, root.querySelector("#rating").value, root.querySelector("#comment").value)); });
  } finally { drawing = false; }
}

async function run(action) {
  const activeButton = root.querySelector("button:focus");
  if (activeButton?.disabled) return;
  const idleLabel = activeButton?.textContent;
  if (activeButton) { activeButton.disabled = true; activeButton.setAttribute("aria-busy", "true"); activeButton.textContent = "Saving…"; }
  try { await action(); showMessage("message", "Updated successfully."); await draw(); }
  catch (error) { if (activeButton) { activeButton.disabled = false; activeButton.removeAttribute("aria-busy"); activeButton.textContent = idleLabel; } showMessage("message", error.message, true); }
}

try {
  await draw();
  window.setInterval(() => {
    if (order && !["DELIVERED", "CANCELLED"].includes(order.status)) draw().catch((error) => showMessage("message", error.message, true));
  }, 20000);
} catch (error) { root.innerHTML = `<div class="empty">${escapeHtml(error.message)}</div>`; }
