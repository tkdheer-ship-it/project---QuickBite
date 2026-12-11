export const escapeHtml = (value = "") =>
  String(value).replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
export const formatCurrency = (n) =>
  new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 2,
  }).format(Number(n) || 0);
export const formatTime = (value) =>
  value ? new Date(value).toLocaleString("en-IN") : "—";
export const formatDate = (value) =>
  value ? new Date(value).toLocaleDateString("en-IN") : "—";
export const generateId = (prefix) =>
  `${prefix || "ID"}${Date.now().toString().slice(-8)}`;
export const isValidEmail = (value) => /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value);
export const isValidPrice = (value) =>
  Number.isFinite(Number(value)) && Number(value) > 0;
export function showMessage(id, text, isError = false) {
  const el = document.getElementById(id);
  if (!el) return;
  el.textContent = text;
  el.className = `message alert${isError ? " alert-error" : ""}`;
}
export function badge(text) {
  const s = String(text || "").toUpperCase();
  let c = "badge-info";
  if (["DELIVERED", "PAID", "AVAILABLE", "OPEN", "APPROVED"].includes(s))
    c = "badge-success";
  if (["CANCELLED", "REJECTED", "CLOSED", "UNAVAILABLE"].includes(s))
    c = "badge-danger";
  if (["PENDING", "PLACED", "PREPARING"].includes(s)) c = "badge-warning";
  return `<span class="badge ${c}">${escapeHtml(s.replaceAll("_", " "))}</span>`;
}
