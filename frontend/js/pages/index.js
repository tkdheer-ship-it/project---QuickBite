import { api } from "../api.js";
import { renderNavbar } from "../auth.js";
import { escapeHtml, badge, formatCurrency } from "../helper.js";
renderNavbar();
const healthStatus = document.getElementById("api-health");
try {
  await api.health.check();
} catch (error) {
  healthStatus.textContent = `Backend unavailable: ${error.message}`;
  healthStatus.classList.add("alert", "alert-error");
}
const root = document.getElementById("restaurant-list");
let restaurants = [];
let restaurantMenus = [];
try {
  restaurants = await api.restaurants.getRestaurants();
  restaurantMenus = await Promise.all(
    restaurants.map((restaurant) => api.menu.getMenuForRestaurant(restaurant.id)),
  );
} catch (error) {
  healthStatus.textContent = `Could not load QuickBite catalog: ${error.message}`;
  healthStatus.classList.add("alert", "alert-error");
}
const menusByRestaurant = new Map(
  restaurants.map((restaurant, index) => [restaurant.id, restaurantMenus[index]]),
);
const search = document.getElementById("restaurant-search");
const sort = document.getElementById("restaurant-sort");
const openOnly = document.getElementById("open-only");
const locationFilter = document.getElementById("location-filter");
const locations = [
  ...new Set(restaurants.map((restaurant) => restaurant.address).filter(Boolean)),
].sort((a, b) => a.localeCompare(b));
locations.forEach((location) => {
  const option = document.createElement("option");
  option.value = location;
  option.textContent = location;
  locationFilter.append(option);
});

function restaurantCard(restaurant) {
  const image =
    restaurant.image ||
    "https://images.unsplash.com/photo-1547592180-85f173990554?w=800&auto=format&fit=crop&q=80";
  return `
    <article class="restaurant-card">
      <img src="${escapeHtml(image)}" alt="${escapeHtml(restaurant.name)}">
      <div class="restaurant-meta">
        <h3>${escapeHtml(restaurant.name)}</h3>
        <span class="rating">${escapeHtml(restaurant.rating ?? "—")}</span>
      </div>
      <p>${escapeHtml(restaurant.description || "")}</p>
      <p class="muted">${escapeHtml(restaurant.address || "")}</p>
      <div class="row-between">
        <span>${badge(restaurant.is_open ? "OPEN" : "CLOSED")}</span>
        <a class="btn btn-primary btn-small" href="menu.html?restaurant=${encodeURIComponent(restaurant.id)}">View menu</a>
      </div>
    </article>`;
}

function drawRestaurants() {
  const query = search.value.trim().toLocaleLowerCase();
  const results = restaurants
    .filter((restaurant) => {
      if (openOnly.checked && !restaurant.is_open) return false;
      if (locationFilter.value && restaurant.address !== locationFilter.value)
        return false;
      const menuText = (menusByRestaurant.get(restaurant.id) || [])
        .map((item) => `${item.name} ${item.description}`)
        .join(" ");
      const searchable = [
        restaurant.name,
        restaurant.description,
        restaurant.address,
        menuText,
      ]
        .join(" ")
        .toLocaleLowerCase();
      return !query || searchable.includes(query);
    })
    .sort((a, b) =>
      sort.value === "name"
        ? a.name.localeCompare(b.name)
        : (Number(b.rating) || 0) - (Number(a.rating) || 0),
    );

  root.innerHTML = results.length
    ? results.map(restaurantCard).join("")
    : `<div class="empty">No restaurants match that search. Try another dish or search term.</div>`;
}

document
  .getElementById("restaurant-search-form")
  .addEventListener("submit", (event) => {
    event.preventDefault();
    drawRestaurants();
    document
      .getElementById("restaurants")
      .scrollIntoView({ behavior: "smooth" });
  });
search.addEventListener("input", drawRestaurants);
sort.addEventListener("change", drawRestaurants);
openOnly.addEventListener("change", drawRestaurants);
locationFilter.addEventListener("change", drawRestaurants);
document.querySelectorAll("[data-category]").forEach((button) => {
  button.addEventListener("click", () => {
    search.value = button.dataset.category;
    drawRestaurants();
    document
      .getElementById("restaurants")
      .scrollIntoView({ behavior: "smooth" });
  });
});
drawRestaurants();

const topRatedRoot = document.getElementById("top-rated-list");
const topRated = [...restaurants]
  .sort((a, b) => (Number(b.rating) || 0) - (Number(a.rating) || 0))
  .slice(0, 3);
topRatedRoot.innerHTML = topRated.length
  ? topRated.map(restaurantCard).join("")
  : `<div class="empty">Restaurant ratings will appear here when available.</div>`;

const dishes = restaurantMenus
  .flat()
  .filter((item) => item.is_available)
  .slice(0, 4);
const dishRoot = document.getElementById("dish-list");
dishRoot.innerHTML =
  dishes
    .map((item) => {
      const restaurant = restaurants.find((x) => x.id === item.restaurant_id);
      const image =
        item.image ||
        "https://images.unsplash.com/photo-1547592180-85f173990554?w=800&auto=format&fit=crop&q=80";
      return `
        <article class="dish-card">
          <img src="${escapeHtml(image)}" alt="${escapeHtml(item.name)}">
          <div class="dish-card-body">
            <h3>${escapeHtml(item.name)}</h3>
            <p>${escapeHtml(restaurant?.name || "")}</p>
            <div class="row-between">
              <span class="price">${formatCurrency(item.price)}</span>
              <a class="btn btn-secondary btn-small" href="menu.html?restaurant=${encodeURIComponent(item.restaurant_id)}">View menu</a>
            </div>
          </div>
        </article>`;
    })
    .join("") || `<div class="empty">Menu highlights will appear here when available.</div>`;
