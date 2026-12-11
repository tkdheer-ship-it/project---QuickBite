import { getCartCount } from "./cart.js";
import { api, clearSession, getStoredUser } from "./api.js";

export function getCurrentUser() {
  return getStoredUser();
}

export async function login(email, password) {
  const session = await api.auth.login({ email, password });
  return session.user;
}

export async function registerAccount({ email, password, full_name }) {
  const session = await api.auth.register({ email, password, full_name });
  return session.user;
}

export function logout() {
  clearSession();
  location.href = "login.html";
}

export const isLoggedIn = () => !!getCurrentUser();

export function getDashboardPath(role) {
  const key = String(role || "").toLowerCase();
  return (
    {
      customer: "customer.html",
      owner: "owner.html",
      delivery: "delivery.html",
    }[key] || "index.html"
  );
}

export function requireRole(role) {
  const user = getCurrentUser();
  if (
    !user ||
    String(user.role).toLowerCase() !== String(role || "").toLowerCase()
  ) {
    location.href = "login.html";
    return null;
  }
  return user;
}

export const getUserRole = () => getCurrentUser()?.role || "guest";
export const getUserName = () => getCurrentUser()?.name || "";

export function renderNavbar() {
  const nav = document.getElementById("navbar");
  if (!nav) return;
  const user = getCurrentUser();
  let links = `<a href="index.html">Home</a>`;
  if (!user)
    links += `<a href="login.html">Login</a><a href="register.html">Register</a>`;
  else {
    links += `<a href="${getDashboardPath(user.role)}">Dashboard</a>`;
    if (user.role === "customer")
      links += `<a href="cart.html">Cart (${getCartCount()})</a>`;
    links += `<a href="#" id="logout-link">Logout</a>`;
  }
  nav.className = "navbar";
  nav.innerHTML = `<div class="container nav-inner"><a class="brand" href="index.html">QuickBite</a><div class="nav-links">${links}</div></div>`;
  document.getElementById("logout-link")?.addEventListener("click", (e) => {
    e.preventDefault();
    logout();
  });
}
