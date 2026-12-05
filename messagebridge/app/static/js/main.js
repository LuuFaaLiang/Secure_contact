const $ = (s, r = document) => r.querySelector(s);
function toast(text, type = "success") {
  const t = document.createElement("div");
  t.className = "toast " + type; t.textContent = text;
  $("#toasts").append(t);
  setTimeout(() => t.remove(), 4500);
}
window.toast = toast;
try { JSON.parse($("#toasts").dataset.flash || "[]").forEach(([c, m]) => toast(m, c)); } catch (e) {}
const themeBtn = $("#theme");
if (themeBtn) themeBtn.onclick = () => {
  const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
  document.documentElement.dataset.theme = next;
  try { localStorage.setItem("theme", next); } catch (e) {}
};
const menu = $("#menu");
if (menu) menu.onclick = () => $("#side").classList.toggle("open");
// confirmation dialog for destructive forms
document.querySelectorAll("form[data-confirm]").forEach(f => f.addEventListener("submit", e => {
  if (f.dataset.ok) return;
  e.preventDefault();
  const d = $("#confirm"); $("#confirm-text").textContent = f.dataset.confirm;
  d.onclose = () => { if (d.returnValue === "yes") { f.dataset.ok = 1; f.submit(); } };
  d.showModal();
}));
