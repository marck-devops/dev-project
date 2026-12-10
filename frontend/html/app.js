// Order management frontend. Data is rendered with textContent (never innerHTML) to avoid XSS.
const NEXT = {
  pending: ["processing", "cancelled"],
  processing: ["shipped", "cancelled"],
  shipped: ["delivered"],
  delivered: [],
  cancelled: [],
};
const money = (n) => `$${Number(n).toFixed(2)}`;
const $ = (id) => document.getElementById(id);

let products = [];
const cart = new Map(); // product_id -> quantity

async function api(path, options = {}) {
  const res = await fetch(`/api${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  const body = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(body.error || `HTTP ${res.status}`);
  return body;
}

function el(tag, props = {}, ...children) {
  const node = Object.assign(document.createElement(tag), props);
  for (const c of children) node.append(c instanceof Node ? c : document.createTextNode(c ?? ""));
  return node;
}

function showMessage(text, ok) {
  const m = $("message");
  m.textContent = text;
  m.className = ok ? "ok" : "err";
}

// ---------- health ----------
async function loadHealth() {
  const badge = $("health");
  try {
    const h = await api("/health");
    badge.textContent = h.database ? "API + DB healthy" : "DB unavailable";
    badge.className = `badge ${h.database ? "ok" : "err"}`;
  } catch {
    badge.textContent = "API unreachable";
    badge.className = "badge err";
  }
}

// ---------- products ----------
async function loadProducts() {
  products = await api("/products");
  const tbody = $("products");
  tbody.replaceChildren();
  for (const p of products) {
    const qty = el("input", { type: "number", min: 1, max: p.stock, value: 1 });
    const add = el("button", { textContent: "Add", disabled: p.stock === 0 });
    add.onclick = () => {
      const q = parseInt(qty.value, 10);
      const already = cart.get(p.id) || 0;
      if (!(q > 0)) return;
      if (q + already > p.stock) return showMessage(`Only ${p.stock} × ${p.name} in stock`, false);
      cart.set(p.id, already + q);
      renderCart();
    };
    tbody.append(el("tr", {},
      el("td", {}, p.sku),
      el("td", {}, p.name),
      el("td", { className: "num" }, money(p.price)),
      el("td", { className: "num" }, String(p.stock)),
      el("td", {}, qty),
      el("td", {}, add)));
  }
  renderCart();
}

// ---------- cart ----------
function renderCart() {
  const tbody = $("cart");
  tbody.replaceChildren();
  let total = 0;
  for (const [pid, qty] of cart) {
    const p = products.find((x) => x.id === pid);
    if (!p) { cart.delete(pid); continue; }
    total += p.price * qty;
    const del = el("button", { textContent: "✕", title: "Remove from cart" });
    del.onclick = () => { cart.delete(pid); renderCart(); };
    tbody.append(el("tr", {},
      el("td", {}, p.name),
      el("td", { className: "num" }, String(qty)),
      el("td", { className: "num" }, money(p.price * qty)),
      el("td", {}, del)));
  }
  if (!cart.size) tbody.append(el("tr", {}, el("td", { colSpan: 4, className: "muted" }, "Cart is empty")));
  $("cart-total").textContent = money(total);
  $("submit").disabled = cart.size === 0;
}

$("order-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const form = new FormData(e.target);
  const payload = {
    customer_name: form.get("customer_name"),
    customer_email: form.get("customer_email"),
    items: [...cart].map(([product_id, quantity]) => ({ product_id, quantity })),
  };
  $("submit").disabled = true;
  try {
    const order = await api("/orders", { method: "POST", body: JSON.stringify(payload) });
    showMessage(`Order #${order.id} placed — total ${money(order.total)}`, true);
    cart.clear();
    e.target.reset();
    await Promise.all([loadProducts(), loadOrders()]);
  } catch (err) {
    showMessage(err.message, false);
    renderCart();
  }
});

// ---------- orders ----------
async function loadOrders() {
  const status = $("status-filter").value;
  const orders = await api(`/orders${status ? `?status=${encodeURIComponent(status)}` : ""}`);
  const tbody = $("orders");
  tbody.replaceChildren();
  if (!orders.length) {
    tbody.append(el("tr", {}, el("td", { colSpan: 7, className: "muted" }, "No orders yet")));
    return;
  }
  for (const o of orders) {
    const actions = el("div", { className: "actions" });
    for (const next of NEXT[o.status]) {
      const b = el("button", { textContent: next === "cancelled" ? "Cancel" : `Mark ${next}` });
      b.onclick = () => changeStatus(o.id, next);
      actions.append(b);
    }
    tbody.append(el("tr", {},
      el("td", {}, String(o.id)),
      el("td", {}, `${o.customer_name} `, el("span", { className: "muted" }, `<${o.customer_email}>`)),
      el("td", { className: "num" }, String(o.item_count)),
      el("td", { className: "num" }, money(o.total)),
      el("td", {}, el("span", { className: `status ${o.status}` }, o.status)),
      el("td", {}, new Date(o.created_at).toLocaleString()),
      el("td", {}, actions)));
  }
}

async function changeStatus(id, status) {
  if (status === "cancelled" && !confirm(`Cancel order #${id}? Stock will be returned.`)) return;
  try {
    await api(`/orders/${id}/status`, { method: "PATCH", body: JSON.stringify({ status }) });
    await Promise.all([loadOrders(), loadProducts()]);
  } catch (err) {
    alert(err.message);
  }
}

// ---------- images (served by nginx from the VM's /opt/images) ----------
const IMAGE_EXT = /\.(png|jpe?g|gif|webp|svg|avif|bmp|ico)$/i;

async function loadGallery() {
  const gallery = $("gallery");
  try {
    const res = await fetch("/images/");
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const entries = await res.json();
    const images = entries.filter((e) => e.type === "file" && IMAGE_EXT.test(e.name));
    gallery.replaceChildren();
    if (images.length === 0) {
      gallery.append(el("p", { className: "muted" }, "No images found in /opt/images"));
      return;
    }
    for (const img of images) {
      const src = `/images/${encodeURIComponent(img.name)}`;
      gallery.append(el("figure", {},
        el("a", { href: src, target: "_blank", rel: "noopener" },
          el("img", { src, alt: img.name, loading: "lazy" })),
        el("figcaption", {}, img.name)));
    }
  } catch (err) {
    gallery.replaceChildren(el("p", { className: "muted" }, `Could not load images (${err.message})`));
  }
}

$("status-filter").addEventListener("change", loadOrders);

loadHealth().catch(() => {});
loadProducts().catch((e) => showMessage(e.message, false));
loadOrders().catch(() => {});
loadGallery().catch(() => {});
