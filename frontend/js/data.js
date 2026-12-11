const KEY = "quickbite-data";
const CATALOG_UPDATES = {
  restaurant: {
    id: "R002",
    oldName: "Pizza Point",
    name: "Pizza Hut",
    oldDescription: "Hot and cheesy pizzas for every mood.",
    description: "Freshly baked pizzas with delicious toppings.",
  },
  menuPrices: {
    M001: { oldPrice: 120, price: 150 },
    M002: { oldPrice: 80, price: 100 },
    M003: { oldPrice: 90, price: 110 },
    M004: { oldPrice: 199, price: 249 },
  },
};
export const DUMMY_DATA = {
  users: [
    {
      id: "U001",
      name: "Rahul Kumar",
      email: "customer@quickbite.com",
      password: "123456",
      role: "customer",
    },
    {
      id: "U002",
      name: "Amit Sharma",
      email: "dosa@quickbite.com",
      password: "123456",
      role: "owner",
      restaurant_id: "R001",
    },
    {
      id: "U003",
      name: "Priya Singh",
      email: "pizza@quickbite.com",
      password: "123456",
      role: "owner",
      restaurant_id: "R002",
    },
    {
      id: "U004",
      name: "Suresh Kumar",
      email: "delivery@quickbite.com",
      password: "123456",
      role: "delivery",
    },
    {
      id: "U005",
      name: "Anjali Kumari",
      email: "delivery2@quickbite.com",
      password: "123456",
      role: "delivery",
    },
  ],
  restaurants: [
    {
      id: "R001",
      name: "Dosa Hut",
      description: "South Indian favourites, made fresh.",
      address: "Campus Market",
      rating: 4.5,
      is_open: true,
      image:
        "https://images.unsplash.com/photo-1668236543090-82eba5ee5976?w=900&auto=format&fit=crop&q=85",
    },
    {
      id: "R002",
      name: CATALOG_UPDATES.restaurant.name,
      description: CATALOG_UPDATES.restaurant.description,
      address: "Main Road",
      rating: 4.3,
      is_open: true,
      image:
        "https://images.unsplash.com/photo-1513104890138-7c749659a591?w=900&auto=format&fit=crop&q=85",
    },
  ],
  menu: [
    {
      id: "M001",
      restaurant_id: "R001",
      name: "Masala Dosa",
      description: "Crispy dosa with potato masala.",
      price: CATALOG_UPDATES.menuPrices.M001.price,
      image:
        "https://images.unsplash.com/photo-1589301760014-d929f3979dbc?w=900&auto=format&fit=crop&q=85",
      is_available: true,
    },
    {
      id: "M002",
      restaurant_id: "R001",
      name: "Idli Sambar",
      description: "Soft idlis with sambar.",
      price: CATALOG_UPDATES.menuPrices.M002.price,
      image:
        "https://images.unsplash.com/photo-1630383249896-424e482df921?w=900&auto=format&fit=crop&q=85",
      is_available: true,
    },
    {
      id: "M003",
      restaurant_id: "R001",
      name: "Plain Dosa",
      description: "Classic crispy dosa.",
      price: CATALOG_UPDATES.menuPrices.M003.price,
      image:
        "https://images.unsplash.com/photo-1668236543090-82eba5ee5976?w=900&auto=format&fit=crop&q=85",
      is_available: true,
    },
    {
      id: "M004",
      restaurant_id: "R002",
      name: "Margherita Pizza",
      description: "Cheese, tomato and basil.",
      price: CATALOG_UPDATES.menuPrices.M004.price,
      image:
        "https://images.unsplash.com/photo-1574071318508-1cdbab80d002?w=900&auto=format&fit=crop&q=85",
      is_available: true,
    },
    {
      id: "M005",
      restaurant_id: "R002",
      name: "Farmhouse Pizza",
      description: "Loaded with fresh vegetables.",
      price: 279,
      image:
        "https://images.unsplash.com/photo-1513104890138-7c749659a591?w=800",
      is_available: true,
    },
    {
      id: "M006",
      restaurant_id: "R002",
      name: "Garlic Bread",
      description: "Toasted garlic bread.",
      price: 99,
      image: "",
      is_available: true,
    },
  ],
  orders: [],
};
function migrateCatalog(saved) {
  let changed = false;
  const restaurant = saved.restaurants?.find(
    (item) => item.id === CATALOG_UPDATES.restaurant.id,
  );
  if (restaurant?.name === CATALOG_UPDATES.restaurant.oldName) {
    restaurant.name = CATALOG_UPDATES.restaurant.name;
    changed = true;
  }
  if (
    restaurant?.description === CATALOG_UPDATES.restaurant.oldDescription
  ) {
    restaurant.description = CATALOG_UPDATES.restaurant.description;
    changed = true;
  }

  for (const item of saved.menu || []) {
    const update = CATALOG_UPDATES.menuPrices[item.id];
    if (update && item.price === update.oldPrice) {
      item.price = update.price;
      changed = true;
    }
  }
  return changed;
}
function load() {
  let saved;
  try {
    saved = JSON.parse(localStorage.getItem(KEY));
  } catch {}
  if (saved && Array.isArray(saved.users)) {
    // Only replace known seeded values, preserving owner-edited catalog data.
    if (migrateCatalog(saved)) localStorage.setItem(KEY, JSON.stringify(saved));
    return saved;
  }
  localStorage.setItem(KEY, JSON.stringify(DUMMY_DATA));
  return structuredClone(DUMMY_DATA);
}
export let data = load();
export function saveData() {
  localStorage.setItem(KEY, JSON.stringify(data));
}
export function resetData() {
  data = structuredClone(DUMMY_DATA);
  saveData();
  return data;
}
