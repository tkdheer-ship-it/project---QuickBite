import { api } from "../api.js";
import { getCurrentUser, renderNavbar } from "../auth.js";
import {
  formatCurrency,
  formatTime,
  escapeHtml,
  badge,
  showMessage,
} from "../helper.js";
renderNavbar();
const user = getCurrentUser();
if (!user || user.role !== "delivery") {
  location.href = "login.html";
} else {
  const root = document.getElementById("delivery-orders");
  let orders = [], dashboard;
  const [restaurants, initialOrders, initialDashboard] = await Promise.all([
    api.restaurants.getRestaurants(), api.delivery.getOrders(), api.delivery.getDashboard(),
  ]);
  orders = initialOrders;
  dashboard = initialDashboard;
  const restaurantsById = new Map(restaurants.map((r) => [r.id, r]));
  async function draw(refresh = false) {
    if (refresh || !dashboard) [orders, dashboard] = await Promise.all([
      api.delivery.getOrders(),
      api.delivery.getDashboard(),
    ]);
    document.getElementById("delivery-stats").innerHTML =
      `<article class="card stat-card"><h3>Assigned for Pickup</h3><p>${dashboard.assigned_count}</p></article><article class="card stat-card"><h3>Out for Delivery</h3><p>${dashboard.out_for_delivery_count}</p></article><article class="card stat-card"><h3>Delivered</h3><p>${dashboard.delivered_count}</p></article>`;
    root.innerHTML =
      orders
        .map((o) => {
          const restaurant = restaurantsById.get(o.restaurant_id);
          const fromName = restaurant?.name || "Restaurant details unavailable";
          const fromAddress =
            restaurant?.address || "Pickup address unavailable";
          const toAddress = o.delivery_address || "Delivery address unavailable";
          const placedTime = o.created_at
            ? `<time datetime="${escapeHtml(o.created_at)}">${escapeHtml(formatTime(o.created_at))}</time>`
            : "Not recorded";
          const deliveredTime = o.delivered_at
            ? `<time datetime="${escapeHtml(o.delivered_at)}">${escapeHtml(formatTime(o.delivered_at))}</time>`
            : o.status === "DELIVERED"
              ? "Not recorded"
              : "Awaiting delivery";

          return `
          <article class="order-card delivery-order-card">
            <div class="row-between">
              <h3>Order ${escapeHtml(o.id)}</h3>
              ${badge(o.status)}
            </div>
            <p class="delivery-order-total">${formatCurrency(o.total)}</p>
            <p><strong>Customer account:</strong> ${escapeHtml(o.customer_id)}</p>
            <p><strong>Items:</strong> ${o.items.map((item) => `${escapeHtml(item.name)} × ${item.quantity}`).join(", ")}</p>
            ${o.notes ? `<p><strong>Delivery notes:</strong> ${escapeHtml(o.notes)}</p>` : ""}
            <div class="delivery-route">
              <div>
                <span class="delivery-detail-label">Deliver from</span>
                <strong>${escapeHtml(fromName)}</strong>
                <span>${escapeHtml(fromAddress)}</span>
              </div>
              <div>
                <span class="delivery-detail-label">Deliver to</span>
                <strong>${escapeHtml(toAddress)}</strong>
              </div>
            </div>
            <div class="delivery-timestamps">
              <p><span>Order placed</span>${placedTime}</p>
              <p><span>Delivered</span>${deliveredTime}</p>
            </div>
            <div class="order-actions">
              ${o.status === "ASSIGNED" ? `<button class="btn btn-primary btn-small" data-id="${escapeHtml(o.id)}" data-status="OUT_FOR_DELIVERY">Picked up</button>` : ""}
              ${o.status === "OUT_FOR_DELIVERY" ? `<button class="btn btn-primary btn-small" data-id="${escapeHtml(o.id)}" data-status="DELIVERED">Mark delivered</button>` : ""}
            </div>
          </article>`;
        })
        .join("") || `<div class="empty">No orders assigned to you yet.</div>`;
  }
  await draw();
  root.addEventListener("click", async (e) => {
    const b = e.target.closest("[data-id]");
    if (!b) return;
    if (b.disabled) return;
    const idleLabel = b.textContent;
    b.disabled = true; b.setAttribute("aria-busy", "true"); b.textContent = "Saving…";
    try {
      const updated = await api.delivery.updateOrderStatus(b.dataset.id, b.dataset.status);
      orders = orders.map((order) => order.id === updated.id ? updated : order);
      if (updated.status === "OUT_FOR_DELIVERY") { dashboard.assigned_count = Math.max(0, dashboard.assigned_count - 1); dashboard.out_for_delivery_count += 1; }
      if (updated.status === "DELIVERED") { dashboard.out_for_delivery_count = Math.max(0, dashboard.out_for_delivery_count - 1); dashboard.delivered_count += 1; }
      showMessage("message", "Order status updated.");
      await draw();
    } catch (err) {
      b.disabled = false; b.removeAttribute("aria-busy"); b.textContent = idleLabel;
      showMessage("message", err.message, true);
    }
  });
}
