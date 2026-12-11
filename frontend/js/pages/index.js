import { api } from "../api.js";
import { renderNavbar } from "../auth.js";
import { escapeHtml, badge, formatCurrency } from "../helper.js";
renderNavbar();
const healthStatus = document.getElementById("api-health");
const root = document.getElementById("restaurant-list");
let restaurants = [];
let restaurantMenus = [];
const menusByRestaurant = new Map();
const menuSearchByRestaurant = new Map();
let allMenuSearchRequest = null;
const search = document.getElementById("restaurant-search");
const sort = document.getElementById("restaurant-sort");
const openOnly = document.getElementById("open-only");
const locationFilter = document.getElementById("location-filter");
let searchableByRestaurant = new Map();

const FOOD_IMAGES = {
  restaurants: {
    "dosa district": "https://images.unsplash.com/photo-1668236543090-82eba5ee5976?w=900&auto=format&fit=crop&q=85",
    "dosa hut": "https://images.unsplash.com/photo-1668236543090-82eba5ee5976?w=900&auto=format&fit=crop&q=85",
    "pizza hut": "https://images.unsplash.com/photo-1513104890138-7c749659a591?w=900&auto=format&fit=crop&q=85",
  },
  dishes: {
    "masala dosa": "https://images.unsplash.com/photo-1589301760014-d929f3979dbc?w=900&auto=format&fit=crop&q=85",
    "idli sambar": "https://images.unsplash.com/photo-1630383249896-424e482df921?w=900&auto=format&fit=crop&q=85",
    "plain dosa": "https://images.unsplash.com/photo-1668236543090-82eba5ee5976?w=900&auto=format&fit=crop&q=85",
    "margherita pizza": "https://images.unsplash.com/photo-1574071318508-1cdbab80d002?w=900&auto=format&fit=crop&q=85",
  },
};
const FALLBACK_IMAGES = {
  restaurant: "https://images.unsplash.com/photo-1547592180-85f173990554?w=900&auto=format&fit=crop&q=80",
  dish: "https://images.unsplash.com/photo-1547592180-85f173990554?w=900&auto=format&fit=crop&q=80",
};

function bindImageFallbacks(container) {
  container.querySelectorAll("img[data-fallback]").forEach((image) => {
    image.addEventListener("error", () => {
      if (image.src !== image.dataset.fallback) image.src = image.dataset.fallback;
    }, { once: true });
  });
}

function setRestaurants(data) {
  restaurants = data;
  searchableByRestaurant = new Map(restaurants.map((restaurant) => [
    restaurant.id,
    [restaurant.name, restaurant.description, restaurant.address].join(" ").toLocaleLowerCase(),
  ]));
  const locations = [...new Set(restaurants.map((restaurant) => restaurant.address).filter(Boolean))]
    .sort((a, b) => a.localeCompare(b));
  locationFilter.replaceChildren(new Option("All locations", ""));
  locations.forEach((location) => locationFilter.add(new Option(location, location)));
  drawRestaurants();
  renderTopRated();
}

function restaurantCard(restaurant) {
  const image = FOOD_IMAGES.restaurants[restaurant.name.trim().toLocaleLowerCase()] || restaurant.image || FALLBACK_IMAGES.restaurant;
  return `
    <article class="restaurant-card">
      <img src="${escapeHtml(image)}" data-fallback="${FALLBACK_IMAGES.restaurant}" alt="${escapeHtml(`${restaurant.name} restaurant, serving ${restaurant.name.toLocaleLowerCase().includes("pizza") ? "freshly baked pizza" : "South Indian dishes"}`)}" loading="lazy" decoding="async">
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
      const menuText = menuSearchByRestaurant.get(restaurant.id) || "";
      const searchable = `${searchableByRestaurant.get(restaurant.id) || ""} ${menuText}`;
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
  bindImageFallbacks(root);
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
    void loadRemainingMenuSearchData();
    document
      .getElementById("restaurants")
      .scrollIntoView({ behavior: "smooth" });
  });
});

async function loadRemainingMenuSearchData() {
  if (!restaurants.length) return;
  if (allMenuSearchRequest) return allMenuSearchRequest;
  allMenuSearchRequest = (async () => {
    const missing = restaurants.filter((restaurant) => !menusByRestaurant.has(restaurant.id));
    const results = await Promise.allSettled(missing.map((restaurant) => api.menu.getMenuForRestaurant(restaurant.id)));
    results.forEach((result, index) => {
      if (result.status !== "fulfilled") return;
      const restaurant = missing[index];
      menusByRestaurant.set(restaurant.id, result.value);
      menuSearchByRestaurant.set(restaurant.id, result.value.map((item) => `${item.name} ${item.description}`).join(" ").toLocaleLowerCase());
    });
    drawRestaurants();
  })();
  return allMenuSearchRequest;
}

search.addEventListener("input", () => {
  if (search.value.trim().length >= 2) void loadRemainingMenuSearchData();
});
const topRatedRoot = document.getElementById("top-rated-list");
function renderTopRated() {
  const topRated = [...restaurants].sort((a, b) => (Number(b.rating) || 0) - (Number(a.rating) || 0)).slice(0, 3);
  topRatedRoot.innerHTML = topRated.length ? topRated.map(restaurantCard).join("") : `<div class="empty">Restaurant ratings will appear here when available.</div>`;
  bindImageFallbacks(topRatedRoot);
}

function renderDishes() {
const dishes = restaurantMenus
  .flat()
  .filter((item) => item.is_available)
  .slice(0, 4);
const dishRoot = document.getElementById("dish-list");
dishRoot.innerHTML =
  dishes
    .map((item) => {
      const restaurant = restaurants.find((x) => x.id === item.restaurant_id);
      const image = FOOD_IMAGES.dishes[item.name.trim().toLocaleLowerCase()] || item.image || FALLBACK_IMAGES.dish;
      return `
        <article class="dish-card">
          <img src="${escapeHtml(image)}" data-fallback="${FALLBACK_IMAGES.dish}" alt="${escapeHtml(`${item.name}${item.name.toLocaleLowerCase().includes("pizza") ? ", topped with mozzarella, tomato and basil" : item.name.toLocaleLowerCase().includes("idli") ? ", served with sambar and chutney" : item.name.toLocaleLowerCase().includes("masala") ? ", filled with spiced potato masala" : ", thin and crisp South Indian rice crepe"}`)}" loading="lazy" decoding="async">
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
bindImageFallbacks(dishRoot);
}
renderDishes();

// Check health alongside the catalog instead of making it a prerequisite for rendering.
const healthRequest = api.health.check().catch((error) => {
  healthStatus.textContent = `Backend unavailable: ${error.message}`;
  healthStatus.classList.add("alert", "alert-error");
});
try {
  const data = await api.restaurants.getRestaurants();
  setRestaurants(data);
  // Menus enrich dish search and highlights, but should not delay the restaurant list.
  const featuredRestaurants = [...data]
    .sort((a, b) => (Number(b.rating) || 0) - (Number(a.rating) || 0))
    .slice(0, 3);
  const menuResults = await Promise.allSettled(featuredRestaurants.map((restaurant) => api.menu.getMenuForRestaurant(restaurant.id)));
  restaurantMenus = menuResults.map((result) => result.status === "fulfilled" ? result.value : []);
  featuredRestaurants.forEach((restaurant, index) => {
    const menu = restaurantMenus[index];
    menusByRestaurant.set(restaurant.id, menu);
    menuSearchByRestaurant.set(restaurant.id, menu.map((item) => `${item.name} ${item.description}`).join(" ").toLocaleLowerCase());
  });
  drawRestaurants();
  renderDishes();
  if (search.value.trim().length >= 2) void loadRemainingMenuSearchData();
} catch (error) {
  healthStatus.textContent = `Could not load QuickBite catalog: ${error.message}`;
  healthStatus.classList.add("alert", "alert-error");
} finally {
  await healthRequest;
}
