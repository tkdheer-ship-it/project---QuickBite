import { api } from "../api.js";
import {
  getCart,
  updateCartQuantity,
  clearCart,
  getCartTotal,
  increaseQuantity,
  decreaseQuantity,
  removeFromCart,
} from "../cart.js";
import { getCurrentUser, renderNavbar } from "../auth.js";
import { escapeHtml, formatCurrency, showMessage } from "../helper.js";
renderNavbar();
const user = getCurrentUser();
if (!user || user.role !== "customer") location.href = "login.html";
const root = document.getElementById("cart-items");
function draw() {
  const c = getCart();
  root.innerHTML = c.items.length
    ? c.items
        .map(
          (i) =>
            `<div class="card row-between"><div><h3>${escapeHtml(i.name)}</h3><p>${formatCurrency(i.price)} each</p></div><div class="quantity"><button data-dec="${i.id}">−</button>${i.quantity}<button data-inc="${i.id}">+</button><button class="btn btn-danger btn-small" data-remove="${i.id}">Remove</button></div></div>`,
        )
        .join("")
    : `<div class="empty">Your cart is empty. <a href="index.html">Browse restaurants</a>.</div>`;
  document.getElementById("cart-total").textContent =
    formatCurrency(getCartTotal());
}
draw();
root.addEventListener("click", (e) => {
  const b = e.target.closest("button");
  if (!b) return;
  if (b.dataset.inc) increaseQuantity(b.dataset.inc);
  if (b.dataset.dec) decreaseQuantity(b.dataset.dec);
  if (b.dataset.remove) removeFromCart(b.dataset.remove);
  draw();
});
document
  .getElementById("checkout-form")
  .addEventListener("submit", async (e) => {
    e.preventDefault();
    const submitButton = e.target.querySelector("button[type='submit']");
    if (submitButton?.disabled) return;
    const c = getCart();
    if (!c.items.length)
      return showMessage("message", "Your cart is empty.", true);
    const address = document.getElementById("delivery-address").value.trim();
    if (!address)
      return showMessage("message", "Enter a delivery address.", true);
    const idleLabel = submitButton?.textContent || "Place Order";
    if (submitButton) { submitButton.disabled = true; submitButton.setAttribute("aria-busy", "true"); submitButton.textContent = "Placing order…"; }
    try {
      const order = await api.orders.createOrder({
        customer_id: user.id,
        restaurant_id: c.restaurant_id,
        items: c.items.map((i) => ({ id: i.id, quantity: i.quantity })),
        delivery_address: address,
      });
      clearCart();
      location.href = `order.html?id=${order.id}`;
    } catch (err) {
      showMessage("message", err.message, true);
    } finally {
      if (submitButton) { submitButton.disabled = false; submitButton.removeAttribute("aria-busy"); submitButton.textContent = idleLabel; }
    }
  });
