import { api } from "../api.js";
import { getCurrentUser, renderNavbar } from "../auth.js";
import { formatCurrency, escapeHtml, badge, showMessage } from "../helper.js";

renderNavbar();
const user = getCurrentUser();
const root = document.getElementById("owner-orders");
if (!user || user.role !== "owner") location.href = "login.html";
else {
  try {
    let orders = [], allReturns = [], partners = [], loaded = false;
    const [dashboard, initialOrders, initialReturns, initialPartners] = await Promise.all([
      api.owner.getDashboard(), api.owner.getOrders(), api.owner.getReturns(), api.owner.getDeliveryPartners(),
    ]);
    orders = initialOrders; allReturns = initialReturns; partners = initialPartners; loaded = true;
    document.getElementById("restaurant-name").textContent = dashboard.restaurant.name;
    document.getElementById("owner-stats").innerHTML = [
      ["Total orders", dashboard.total_orders], ["Active orders", dashboard.active_orders],
      ["Delivered", dashboard.delivered_orders], ["Cancelled", dashboard.cancelled_orders],
      ["Revenue", formatCurrency(dashboard.total_revenue_inr)], ["Pending returns", dashboard.pending_returns],
      ["Menu items available", `${dashboard.available_menu_items}/${dashboard.total_menu_items}`],
    ].map(([label, value]) => `<article class="card stat-card"><h3>${label}</h3><p>${value}</p></article>`).join("");
    if (dashboard.recent_reminders?.length) {
      document.getElementById("owner-stats").insertAdjacentHTML("afterend", `<section class="section"><h2>Recent reminders</h2>${dashboard.recent_reminders.map((r) => `<article class="card"><p>${escapeHtml(r.message)}</p><small>${escapeHtml(r.created_at)}</small></article>`).join("")}</section>`);
    }
    async function draw(refresh = false) {
      if (refresh || !loaded) {
        [orders, allReturns, partners] = await Promise.all([
          api.owner.getOrders(), api.owner.getReturns(), api.owner.getDeliveryPartners(),
        ]);
        loaded = true;
      }
      root.innerHTML = orders.map((o) => `<article class="order-card"><div class="row-between"><h3>Order ${escapeHtml(o.id)}</h3>${badge(o.status)}</div><p>${formatCurrency(o.total)} · ${escapeHtml(o.delivery_address)}</p><p>${o.items.map((i) => `${escapeHtml(i.name)} × ${i.quantity}`).join(", ")}</p><div class="order-actions">${o.status === "PLACED" ? `<button class="btn btn-primary btn-small" data-id="${escapeHtml(o.id)}" data-status="ACCEPTED">Accept</button>` : ""}${o.status === "ACCEPTED" ? `<button class="btn btn-primary btn-small" data-id="${escapeHtml(o.id)}" data-status="PREPARING">Start preparing</button>` : ""}${o.status === "PREPARING" ? `<button class="btn btn-primary btn-small" data-id="${escapeHtml(o.id)}" data-status="READY">Mark ready</button>` : ""}${["PLACED", "ACCEPTED", "PREPARING", "READY", "ASSIGNED"].includes(o.status) ? `<button class="btn btn-danger btn-small" data-id="${escapeHtml(o.id)}" data-status="CANCELLED">Cancel</button>` : ""}${o.status === "READY" ? `<select aria-label="Delivery partner" data-partner-for="${escapeHtml(o.id)}"><option value="">Assign delivery partner</option>${partners.map((p) => `<option value="${escapeHtml(p.id)}">${escapeHtml(p.full_name)}</option>`).join("")}</select><button class="btn btn-secondary btn-small" data-assign="${escapeHtml(o.id)}">Assign</button>` : ""}</div></article>`).join("") || `<div class="empty">No orders received yet.</div>`;
      root.insertAdjacentHTML("beforeend", `<h2>Return / refund requests</h2>${allReturns.map((o) => `<article class="order-card"><div class="row-between"><h3>Order ${escapeHtml(o.id)}</h3>${badge(o.return_status)}</div><p>${escapeHtml(o.return_reason || "")}</p>${o.return_admin_note ? `<p>Decision note: ${escapeHtml(o.return_admin_note)}</p>` : ""}${o.return_status === "requested" ? `<button class="btn btn-primary btn-small" data-return="${escapeHtml(o.id)}" data-decision="approved">Approve refund</button> <button class="btn btn-secondary btn-small" data-return="${escapeHtml(o.id)}" data-decision="rejected">Reject</button>` : ""}</article>`).join("") || `<p class="muted">No return requests.</p>`}`);
    }
    await draw();
    root.addEventListener("click", async (event) => {
      const button = event.target.closest("button"); if (!button) return;
      if (button.disabled) return;
      const idleLabel = button.textContent;
      button.disabled = true; button.setAttribute("aria-busy", "true"); button.textContent = "Saving…";
      try {
        if (button.dataset.status) {
          const updated = await api.owner.updateOrderStatus(button.dataset.id, button.dataset.status);
          orders = orders.map((order) => order.id === updated.id ? updated : order);
        }
        if (button.dataset.assign) {
          const partnerId = root.querySelector(`[data-partner-for="${CSS.escape(button.dataset.assign)}"]`)?.value;
          if (!partnerId) { button.disabled = false; button.removeAttribute("aria-busy"); button.textContent = idleLabel; return showMessage("message", "Choose a delivery partner first.", true); }
          const updated = await api.delivery.assignDeliveryPartner(button.dataset.assign, partnerId);
          orders = orders.map((order) => order.id === updated.id ? updated : order);
        }
        if (button.dataset.return) {
          const updated = await api.owner.decideReturn(button.dataset.return, button.dataset.decision, prompt("Optional decision note:") || null);
          allReturns = allReturns.map((order) => order.id === updated.id ? updated : order);
        }
        await draw();
      } catch (error) { showMessage("message", error.message, true); button.disabled = false; button.removeAttribute("aria-busy"); button.textContent = idleLabel; }
    });
  } catch (error) { showMessage("message", error.message, true); }
}
