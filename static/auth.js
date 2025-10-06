// static/auth.js
async function checkAuth() {
  // Проверяем наличие cookie "admin_token" (через запрос к защищённому маршруту)
  try {
    const res = await fetch(`${BASE_URL}/api/posts?limit=1`, { credentials: "include" });
    if (res.ok) {
      const btn = document.getElementById("authBtn");
      if (btn) {
        btn.textContent = "🚪 Выйти";
        btn.onclick = logout;
      }
    } else {
      setLoginButton();
    }
  } catch {
    setLoginButton();
  }
}

function setLoginButton() {
  const btn = document.getElementById("authBtn");
  if (btn) {
    btn.textContent = "🔐 Войти";
    btn.onclick = () => (window.location.href = "/login");
  }
}

async function logout() {
  if (!confirm("Выйти из аккаунта?")) return;
  await fetch(`${BASE_URL}/api/logout`, {
    method: "POST",
    credentials: "include",
  });
  location.reload();
}

document.addEventListener("DOMContentLoaded", checkAuth);