import { api } from "../api.js";
import { addToCart, getCartCount } from "../cart.js";
import { getCurrentUser, renderNavbar } from "../auth.js";
import { escapeHtml, formatCurrency, badge, showMessage } from "../helper.js";
renderNavbar();
const id = new URLSearchParams(location.search).get("restaurant");
const restaurant = await api.restaurants.getRestaurant(id);
document.getElementById("cart-count").textContent = getCartCount();
const title = document.getElementById("restaurant-title"),
  desc = document.getElementById("restaurant-description"),
  image = document.getElementById("restaurant-image"),
  root = document.getElementById("menu-list");
let menuItems = [];
if (!restaurant) {
  title.textContent = "Restaurant not found";
  image.hidden = true;
  root.innerHTML = "";
} else {
  title.textContent = restaurant.name;
  desc.textContent = restaurant.description;
  image.src =
    restaurant.image ||
    "https://images.unsplash.com/photo-1547592180-85f173990554?w=800&auto=format&fit=crop&q=80";
  image.alt = `${restaurant.name} restaurant`;
  menuItems = await api.menu.getMenuForRestaurant(id);
  root.innerHTML =
    menuItems
      .map(
        (m) =>
          `<article class="menu-card"><img src="${escapeHtml(m.image || "")}" alt="${escapeHtml(m.name)}"><h3>${escapeHtml(m.name)}</h3><p>${escapeHtml(m.description)}</p><p class="price">${formatCurrency(m.price)}</p>${badge(m.is_available ? "AVAILABLE" : "UNAVAILABLE")}${getCurrentUser()?.role === "customer" && m.is_available ? `<div class="actions"><button class="btn btn-primary" data-add="${m.id}">Add to cart</button></div>` : ""}</article>`,
      )
      .join("") || `<div class="empty">No menu items yet.</div>`;
}
root.addEventListener("click", async (e) => {
  const btn = e.target.closest("[data-add]");
  if (!btn) return;
  const item = menuItems.find((candidate) => candidate.id === btn.dataset.add);
  if (!getCurrentUser()) return (location.href = "login.html");
  if (!item || btn.disabled) return;
  if (addToCart(item, item.restaurant_id)) {
    showMessage("message", `${item.name} added to cart.`);
    document.getElementById("cart-count").textContent = getCartCount();
  }
});
