import { api } from "../api.js";
import { getCurrentUser, renderNavbar } from "../auth.js";
import {
  escapeHtml,
  formatCurrency,
  showMessage,
  isValidPrice,
  badge,
} from "../helper.js";
renderNavbar();
const user = getCurrentUser();
if (!user || user.role !== "owner" || !user.restaurant_id) {
  showMessage(
    "message",
    "This owner account is not linked to a restaurant.",
    true,
  );
} else {
  const root = document.getElementById("owner-menu-list");
  let items = [];
  async function draw(refresh = false) {
    if (refresh || !items.length) items = await api.owner.getMenu();
    root.innerHTML =
      items
        .map(
          (i) =>
            `<article class="menu-card"><img src="${escapeHtml(i.image || "")}" alt="${escapeHtml(i.name)}"><h3>${escapeHtml(i.name)}</h3><p>${escapeHtml(i.description)}</p><p class="price">${formatCurrency(i.price)}</p>${badge(i.is_available ? "AVAILABLE" : "UNAVAILABLE")}<div class="actions"><button class="btn btn-secondary btn-small" data-toggle="${i.id}">${i.is_available ? "Mark unavailable" : "Make available"}</button><button class="btn btn-secondary btn-small" data-edit="${i.id}">Edit dish</button></div></article>`,
        )
        .join("") || `<div class="empty">No dishes added yet.</div>`;
  }
  await draw();
  document
    .getElementById("add-menu-form")
    .addEventListener("submit", async (e) => {
      e.preventDefault();
      const name = document.getElementById("dish-name").value.trim(),
        description = document.getElementById("dish-description").value.trim(),
        price = document.getElementById("dish-price").value,
        image = document.getElementById("dish-image").value.trim();
      if (!name || !isValidPrice(price))
        return showMessage(
          "message",
          "Enter a dish name and valid price.",
          true,
        );
      const button = e.target.querySelector("button[type='submit']");
      if (button?.disabled) return;
      if (button) { button.disabled = true; button.setAttribute("aria-busy", "true"); button.textContent = "Adding…"; }
      try { const created = await api.menu.addMenuItem({
        restaurant_id: user.restaurant_id,
        name,
        description,
        price: Number(price),
        image,
      }); items.push(created); } catch (err) { showMessage("message", err.message, true); return; }
      finally { if (button) { button.disabled = false; button.removeAttribute("aria-busy"); button.textContent = "Add Dish"; } }
      e.target.reset();
      showMessage("message", "Dish added successfully.");
      await draw();
    });
  root.addEventListener("click", async (e) => {
    const b = e.target.closest("button");
    if (!b) return;
    if (b.disabled) return;
    const idleLabel = b.textContent; b.disabled = true; b.setAttribute("aria-busy", "true"); b.textContent = "Saving…";
    try { if (b.dataset.toggle) {
      const item = items.find((candidate) => candidate.id === b.dataset.toggle);
      if (item) { const updated = await api.menu.toggleAvailability(item.id, !item.is_available); items = items.map((candidate) => candidate.id === updated.id ? updated : candidate); }
    }
    if (b.dataset.edit) {
      const item = items.find((candidate) => candidate.id === b.dataset.edit);
      if (!item) throw new Error("Menu item could not be found.");
      const name = prompt("Dish name", item.name);
      if (name === null) return;
      const description = prompt("Description", item.description || "");
      if (description === null) return;
      const price = prompt("Price in INR", item.price);
      if (price === null) return;
      const image = prompt("Image URL (optional)", item.image || "");
      if (image === null) return;
      if (!name.trim() || !isValidPrice(price)) {
        showMessage("message", "Enter a dish name and valid price.", true);
        return;
      }
      const updated = await api.menu.updateMenuItem(item.id, {
        name: name.trim(), description: description.trim(), price: Number(price),
        image_url: image.trim() || null,
      });
      items = items.map((candidate) => candidate.id === updated.id ? updated : candidate);
    }
    await draw(); } catch (err) { showMessage("message", err.message, true); }
    finally { if (b.isConnected) { b.disabled = false; b.removeAttribute("aria-busy"); b.textContent = idleLabel; } }
  });
}
