import { login, getCurrentUser, getDashboardPath } from "../auth.js";
import { showMessage, isValidEmail } from "../helper.js";
import { renderNavbar } from "../auth.js";
renderNavbar();
if (getCurrentUser()) location.href = getDashboardPath(getCurrentUser().role);
document.getElementById("login-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const email = document.getElementById("email").value.trim(),
    password = document.getElementById("password").value;
  if (!isValidEmail(email))
    return showMessage("message", "Enter a valid email address.", true);
  const button = e.target.querySelector("button[type='submit']");
  const idleLabel = button?.textContent || "Log in";
  if (button) { button.disabled = true; button.setAttribute("aria-busy", "true"); button.textContent = "Signing in…"; }
  try {
    const user = await login(email, password);
    location.href = getDashboardPath(user.role);
  } catch (err) {
    showMessage("message", err.message || "Incorrect email or password.", true);
  } finally {
    if (button) { button.disabled = false; button.removeAttribute("aria-busy"); button.textContent = idleLabel; }
  }
});
