import {
  registerAccount,
  getCurrentUser,
  getDashboardPath,
  renderNavbar,
} from "../auth.js";
import { showMessage, isValidEmail } from "../helper.js";
renderNavbar();
if (getCurrentUser()) location.href = getDashboardPath(getCurrentUser().role);
document.getElementById("register-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const name = document.getElementById("full-name").value.trim(),
    email = document.getElementById("email").value.trim().toLowerCase(),
    password = document.getElementById("password").value;
  if (!name || !isValidEmail(email) || password.length < 6)
    return showMessage(
      "message",
      "Enter valid details. Password must be at least 6 characters.",
      true,
    );
  const button = e.target.querySelector("button[type='submit']");
  const idleLabel = button?.textContent || "Create account";
  if (button) { button.disabled = true; button.setAttribute("aria-busy", "true"); button.textContent = "Creating account…"; }
  try {
    const user = await registerAccount({
      email,
      password,
      full_name: name,
    });
    location.href = getDashboardPath(user.role);
  } catch (err) {
    showMessage("message", err.message || "Could not create the account.", true);
  } finally {
    if (button) { button.disabled = false; button.removeAttribute("aria-busy"); button.textContent = idleLabel; }
  }
});
