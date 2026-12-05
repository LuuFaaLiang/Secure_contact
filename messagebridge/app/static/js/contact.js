const form = document.getElementById("contact-form");
const btn = document.getElementById("send");
const csrf = document.querySelector('meta[name="csrf-token"]').content;
const count = document.getElementById("count");
let busy = false;
form.message.addEventListener("input", () => count.textContent = form.message.value.length);
document.querySelectorAll(".chip").forEach(c => c.onclick = () => {
  form.category.value = c.dataset.cat; form.subject.focus();
  form.scrollIntoView({ behavior: "smooth", block: "center" });
});
function showErrors(errors) {
  form.querySelectorAll(".err").forEach(e => e.textContent = "");
  Object.entries(errors).forEach(([k, v]) => {
    const el = form.elements[k];
    if (el) el.parentElement.querySelector(".err").textContent = v;
    else toast(v, "error");
  });
}
function clientValidate() {
  const e = {}, v = n => form[n].value.trim();
  if (!v("name")) e.name = "Name is required.";
  if (!/^[^@\s]+@[^@\s]+\.[^@\s]{2,}$/.test(v("email"))) e.email = "Enter a valid email address.";
  if (!v("subject")) e.subject = "Subject is required.";
  if (v("message").length < 10) e.message = "Message must be at least 10 characters.";
  return e;
}
form.addEventListener("submit", async ev => {
  ev.preventDefault();
  if (busy) return;                       // blocks duplicate submissions
  const local = clientValidate(); showErrors(local);
  if (Object.keys(local).length) return;
  busy = true; btn.classList.add("loading"); btn.disabled = true;
  try {
    const body = Object.fromEntries(new FormData(form));
    const r = await fetch("/api/messages", { method: "POST",
      headers: { "Content-Type": "application/json", "X-CSRFToken": csrf }, body: JSON.stringify(body) });
    const d = await r.json();
    if (d.ok) {
      toast("Message sent. Thank you!");
      document.getElementById("thanks-text").textContent = d.thank_you || "We received your message.";
      document.getElementById("thanks").hidden = false;
      form.reset(); count.textContent = 0; showErrors({});
    } else showErrors(d.errors || { form: "Could not send." });
  } catch (e) { toast("Network error. Please try again.", "error"); }
  busy = false; btn.classList.remove("loading"); btn.disabled = false;
});
