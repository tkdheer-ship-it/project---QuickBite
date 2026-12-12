// Override this in localStorage (`quickbite-api-url`) when using a remote API.
export const API_BASE_URL = (localStorage.getItem("quickbite-api-url") || "https://project-quickbite.onrender.com").replace(/\/$/, "");

const TOKEN_KEY = "quickbite-access-token";
const USER_KEY = "quickbite-current-user";

export function getToken() {
  try {
    return localStorage.getItem(TOKEN_KEY) || null;
  } catch {
    return null;
  }
}

export function getStoredUser() {
  try {
    const raw = localStorage.getItem(USER_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw);
    if (!parsed || typeof parsed !== "object" || !parsed.id) return null;
    return normalizeUser(parsed);
  } catch {
    return null;
  }
}

export function saveSession(session = {}) {
  const token = session.access_token || session.token || null;
  const user = session.user ? normalizeUser(session.user) : null;

  if (token) {
    localStorage.setItem(TOKEN_KEY, token);
  }
  if (user) {
    localStorage.setItem(USER_KEY, JSON.stringify(user));
  }
  return { token, user };
}

export function clearSession() {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(USER_KEY);
}

function normalizeUser(user) {
  if (!user) return null;
  const role = String(user.role || "").toLowerCase();
  return {
    ...user,
    role,
    name: user.full_name || user.name || user.email || "",
  };
}

function normalizeRestaurant(r) {
  if (!r) return null;
  return {
    ...r,
    address: r.address_text ?? r.address ?? "",
    is_open: r.is_active ?? r.is_open ?? true,
    image: r.image_url ?? r.image ?? "",
  };
}

function normalizeMenuItem(m) {
  if (!m) return null;
  return {
    ...m,
    price: Number(m.price_inr ?? m.price ?? 0),
    image: m.image_url ?? m.image ?? "",
  };
}

function normalizeOrder(o) {
  if (!o) return null;
  const items = Array.isArray(o.items)
    ? o.items.map((item) => ({
        ...item,
        name: item.item_name_snapshot ?? item.name ?? "",
        price: Number(item.unit_price_snapshot ?? item.price ?? 0),
      }))
    : [];
  return {
    ...o,
    items,
    total: Number(o.subtotal_inr ?? o.total ?? 0),
    delivery_address: o.delivery_address_text ?? o.delivery_address ?? "",
    created_at: o.placed_at ?? o.created_at ?? null,
    delivered_at: o.status === "DELIVERED" ? o.updated_at : null,
  };
}

function extractErrorMessage(payload, fallback) {
  if (!payload || typeof payload !== "object") return fallback;
  if (typeof payload.details === "string") {
    if (Array.isArray(payload.errors) && payload.errors.length) {
      const first = payload.errors[0];
      const field = Array.isArray(first.loc) ? first.loc.at(-1) : null;
      return field && first.msg
        ? `${field}: ${first.msg}`
        : first.msg || payload.details;
    }
    return payload.details;
  }
  if (typeof payload.detail === "string") return payload.detail;
  return fallback;
}

export async function apiFetch(path, options = {}) {
  const {
    method = "GET",
    body,
    headers = {},
    auth = true,
    redirectOn401 = true,
  } = options;

  const requestHeaders = { ...headers };
  if (body !== undefined && !requestHeaders["Content-Type"]) {
    requestHeaders["Content-Type"] = "application/json";
  }

  const token = auth ? getToken() : null;
  if (token) {
    requestHeaders.Authorization = `Bearer ${token}`;
  }

  let response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      method,
      headers: requestHeaders,
      body:
        body === undefined
          ? undefined
          : typeof body === "string"
            ? body
            : JSON.stringify(body),
    });
  } catch {
    throw new Error(
      `Unable to reach the QuickBite server at ${API_BASE_URL}. Make sure FastAPI is running.`,
    );
  }

  const text = await response.text();
  let payload = null;
  if (text) {
    try {
      payload = JSON.parse(text);
    } catch {
      payload = null;
    }
  }

  if (response.status === 401 && redirectOn401) {
    clearSession();
    if (!location.pathname.endsWith("login.html")) {
      location.href = "login.html";
    }
    throw new Error(
      extractErrorMessage(payload, "Session expired. Please log in again."),
    );
  }

  if (!response.ok) {
    throw new Error(
      extractErrorMessage(payload, `Request failed (${response.status})`),
    );
  }

  return payload;
}

export const api = {
  health: {
    check: () => apiFetch("/health", { auth: false, redirectOn401: false }),
  },
  auth: {
    register: async ({ email, password, full_name }) => {
      const data = await apiFetch("/auth/register", {
        method: "POST",
        body: { email, password, full_name },
        auth: false,
        redirectOn401: false,
      });
      return saveSession(data);
    },
    login: async ({ email, password }) => {
      const data = await apiFetch("/auth/login", {
        method: "POST",
        body: { email, password },
        auth: false,
        redirectOn401: false,
      });
      return saveSession(data);
    },
    me: async () => {
      const user = await apiFetch("/auth/me");
      const token = getToken();
      saveSession({ token, user });
      return normalizeUser(user);
    },
  },
  restaurants: {
    getRestaurants: async (page = 1, limit = 100) => {
      const data = await apiFetch(`/restaurants?page=${page}&limit=${limit}`, {
        auth: false,
        redirectOn401: false,
      });
      return (data?.items || []).map(normalizeRestaurant);
    },
    getRestaurant: async (id) => {
      if (!id) return null;
      try {
        const data = await apiFetch(
          `/restaurants/${encodeURIComponent(id)}`,
          { auth: false, redirectOn401: false },
        );
        return normalizeRestaurant(data);
      } catch {
        return null;
      }
    },
    getRestaurantById: async (id) => api.restaurants.getRestaurant(id),
  },
  menu: {
    getMenuForRestaurant: async (id, page = 1, limit = 100) => {
      if (!id) return [];
      const data = await apiFetch(
        `/restaurants/${encodeURIComponent(id)}/menu?page=${page}&limit=${limit}`,
        { auth: false, redirectOn401: false },
      );
      return (data?.items || []).map(normalizeMenuItem);
    },
    getMenuItem: async (id) => {
      if (!id) return null;
      try {
        const data = await apiFetch(`/menu/${encodeURIComponent(id)}`, {
          auth: false,
          redirectOn401: false,
        });
        return normalizeMenuItem(data);
      } catch {
        return null;
      }
    },
    addMenuItem: async (item) => {
      const data = await apiFetch("/owner/menu", {
        method: "POST",
        body: {
          name: item.name,
          description: item.description || "",
          price_inr: Number(item.price_inr ?? item.price),
          is_available: item.is_available ?? true,
          image_url: item.image_url || item.image || null,
        },
      });
      return normalizeMenuItem(data);
    },
    updateMenuItem: async (id, patch) => {
      const body = {};
      if (patch.name !== undefined) body.name = patch.name;
      if (patch.description !== undefined) body.description = patch.description;
      if (patch.price_inr !== undefined || patch.price !== undefined) {
        body.price_inr = Number(patch.price_inr ?? patch.price);
      }
      if (patch.is_available !== undefined) body.is_available = patch.is_available;
      if (patch.image_url !== undefined || patch.image !== undefined) {
        body.image_url = patch.image_url ?? patch.image ?? null;
      }
      const data = await apiFetch(`/owner/menu/${encodeURIComponent(id)}`, {
        method: "PUT",
        body,
      });
      return normalizeMenuItem(data);
    },
    toggleAvailability: async (id, isAvailable) => {
      const data = await apiFetch(
        `/owner/menu/${encodeURIComponent(id)}/availability`,
        {
          method: "PATCH",
          body: { is_available: Boolean(isAvailable) },
        },
      );
      return normalizeMenuItem(data);
    },
  },
  orders: {
    getOrders: async (page = 1, limit = 100) => {
      const data = await apiFetch(`/orders?page=${page}&limit=${limit}`);
      return (data?.items || []).map(normalizeOrder);
    },
    getOrderById: async (id) => {
      if (!id) return null;
      const data = await apiFetch(`/orders/${encodeURIComponent(id)}`);
      return normalizeOrder(data);
    },
    getOrdersForCustomer: async () => api.orders.getOrders(),
    getAIOrderInsights: async (prompt_type, question = null) =>
      apiFetch("/ai/orders/insights", {
        method: "POST",
        body: { prompt_type, ...(question ? { question } : {}) },
      }),
    getOrdersForRestaurant: async () => api.owner.getOrders(),
    getOrdersForDelivery: async () => api.delivery.getOrders(),
    createOrder: async (payload) => {
      const data = await apiFetch("/orders", {
        method: "POST",
        body: {
          restaurant_id: payload.restaurant_id,
          items: (payload.items || []).map((i) => ({
            menu_item_id: i.menu_item_id ?? i.id,
            quantity: Number(i.quantity),
          })),
          delivery_address_text:
            payload.delivery_address_text ?? payload.delivery_address,
          notes: payload.notes ?? null,
        },
      });
      return normalizeOrder(data);
    },
    updateOrderStatus: async (id, status) => normalizeOrder(await apiFetch(`/orders/${encodeURIComponent(id)}/status`, { method: "PATCH", body: { status } })),
    cancelOrder: async (id) => {
      const data = await apiFetch(`/orders/${encodeURIComponent(id)}/cancel`, {
        method: "POST",
      });
      return normalizeOrder(data);
    },
    updateAddress: async (id, delivery_address_text) =>
      normalizeOrder(await apiFetch(`/orders/${encodeURIComponent(id)}/address`, {
        method: "PATCH",
        body: { delivery_address_text },
      })),
    getPayment: async (id) =>
      apiFetch(`/orders/${encodeURIComponent(id)}/payment`),
    requestReturn: async (id, reason) => {
      const data = await apiFetch(
        `/orders/${encodeURIComponent(id)}/return-request`,
        {
          method: "POST",
          body: { reason },
        },
      );
      return normalizeOrder(data);
    },
    submitReview: async (id, rating, comment = "") =>
      apiFetch(`/orders/${encodeURIComponent(id)}/review`, {
        method: "POST",
        body: { rating: Number(rating), comment },
      }),
  },
  owner: {
    getDashboard: async () => apiFetch("/owner/dashboard"),
    getMenu: async (page = 1, limit = 100) => {
      const data = await apiFetch(`/owner/menu?page=${page}&limit=${limit}`);
      return (data?.items || []).map(normalizeMenuItem);
    },
    getOrders: async (page = 1, limit = 100) => {
      const data = await apiFetch(`/owner/orders?page=${page}&limit=${limit}`);
      return (data?.items || []).map(normalizeOrder);
    },
    updateOrderStatus: async (id, status, deliveryPartnerId = null) => {
      const body = { status };
      if (deliveryPartnerId) body.delivery_partner_id = deliveryPartnerId;
      const data = await apiFetch(
        `/owner/orders/${encodeURIComponent(id)}/status`,
        { method: "PATCH", body },
      );
      return normalizeOrder(data);
    },
    getReturns: async (page = 1, limit = 100) => {
      const data = await apiFetch(`/owner/returns?page=${page}&limit=${limit}`);
      return (data?.items || []).map(normalizeOrder);
    },
    decideReturn: async (id, decision, adminNote = null) => {
      const data = await apiFetch(`/restaurant/orders/${encodeURIComponent(id)}/return-decision`, {
        method: "POST",
        body: { decision: decision === "approved" ? "approve" : "reject", admin_note: adminNote },
      });
      return normalizeOrder(data);
    },
    getDeliveryPartners: async () => apiFetch("/owner/delivery-partners"),
  },
  delivery: {
    getDashboard: async () => apiFetch("/delivery/dashboard"),
    getOrders: async (page = 1, limit = 100) => {
      const data = await apiFetch(
        `/delivery/orders?page=${page}&limit=${limit}`,
      );
      return (data?.items || []).map(normalizeOrder);
    },
    updateOrderStatus: async (id, status) => {
      const data = await apiFetch(
        `/delivery/orders/${encodeURIComponent(id)}/status`,
        {
          method: "PATCH",
          body: { status },
        },
      );
      return normalizeOrder(data);
    },
    assignDeliveryPartner: async (id, partnerId) => normalizeOrder(await apiFetch(`/owner/orders/${encodeURIComponent(id)}/status`, { method: "PATCH", body: { status: "ASSIGNED", delivery_partner_id: partnerId } })),
  },
  reviews: {
    getRestaurantReviews: async (restaurantId, page = 1, limit = 100) =>
      apiFetch(
        `/restaurants/${encodeURIComponent(restaurantId)}/reviews?page=${page}&limit=${limit}`,
        { auth: false, redirectOn401: false },
      ),
  },
};
