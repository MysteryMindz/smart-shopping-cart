const productsRoot = document.querySelector("#products");
const cartRoot = document.querySelector("#cart-items");
const cartEmpty = document.querySelector("#cart-empty");
const itemCount = document.querySelector("#item-count");
const total = document.querySelector("#total");
const eventsRoot = document.querySelector("#events");
const statusRoot = document.querySelector("#status");
const toast = document.querySelector("#toast");

const money = (paise) => new Intl.NumberFormat("en-IN", {
  style: "currency",
  currency: "INR",
}).format(paise / 100);

function showToast(message, isError = false) {
  toast.textContent = message;
  toast.className = `toast show${isError ? " error" : ""}`;
  window.clearTimeout(showToast.timer);
  showToast.timer = window.setTimeout(() => toast.className = "toast", 2800);
}

async function api(path, options = {}) {
  const response = await fetch(path, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  if (!response.ok) throw new Error(`Request failed (${response.status})`);
  return response.json();
}

function renderProducts(products) {
  productsRoot.innerHTML = products.map(product => `
    <article class="product-card">
      <div class="product-icon" aria-hidden="true">${product.emoji}</div>
      <div>
        <h3>${product.name}</h3>
        <div class="product-meta">${product.category}</div>
        <div class="price">${money(product.price_paise)}</div>
      </div>
      <div class="product-actions">
        <button class="action-button add" data-product="${product.id}" data-action="ADD">A → B &nbsp; Add</button>
        <button class="action-button remove" data-product="${product.id}" data-action="REMOVE">B → A &nbsp; Remove</button>
      </div>
    </article>
  `).join("");
}

function renderCart(cart) {
  cartEmpty.hidden = cart.items.length > 0;
  cartRoot.innerHTML = cart.items.map(item => `
    <div class="cart-item">
      <div>
        <p><span aria-hidden="true">${item.emoji}</span> <strong>${item.name}</strong></p>
        <p class="small">${item.quantity} × ${money(item.price_paise)}</p>
      </div>
      <strong>${money(item.line_total_paise)}</strong>
    </div>
  `).join("");
  itemCount.textContent = cart.total_items;
  total.textContent = money(cart.total_paise);
}

function renderEvents(events) {
  if (!events.length) {
    eventsRoot.innerHTML = '<div class="empty-state">No scan events yet.</div>';
    return;
  }
  eventsRoot.innerHTML = events.map(event => {
    const accepted = Boolean(event.accepted);
    const label = accepted ? event.action : "REJECTED";
    const title = event.product_name || event.product_id || "Unrecognized scan";
    const detail = accepted
      ? `${Math.round(event.confidence * 100)}% confidence · ${event.winning_frames}/${event.total_frames} frames`
      : event.reason;
    return `
      <div class="event ${accepted ? "" : "rejected"}">
        <span class="event-badge">${label}</span>
        <div><p><strong>${title}</strong></p><p class="event-detail">${detail}</p></div>
        <time class="event-time">${event.created_at} UTC</time>
      </div>`;
  }).join("");
}

async function refresh() {
  const [health, products, cart, events] = await Promise.all([
    api("/api/health"), api("/api/products"), api("/api/cart"), api("/api/events"),
  ]);
  statusRoot.className = "status online";
  statusRoot.innerHTML = `<span></span> ${health.mode}`;
  renderProducts(products);
  renderCart(cart);
  renderEvents(events);
}

async function simulate(productId, action, button) {
  const sensorSequence = action === "ADD" ? ["A", "B"] : ["B", "A"];
  const frames = [0.96, 0.92, 0.89].map(confidence => ({ product_id: productId, confidence }));
  document.querySelectorAll(".action-button").forEach(element => element.disabled = true);
  button.textContent = "Processing…";
  try {
    const result = await api("/api/scans", {
      method: "POST",
      body: JSON.stringify({ sensor_sequence: sensorSequence, frames, source: "web-simulator" }),
    });
    renderCart(result.cart);
    renderEvents(await api("/api/events"));
    showToast(
      result.accepted
        ? `${result.product_name} ${result.action === "ADD" ? "added" : "removed"}. Simulated single beep.`
        : `${result.reason} Simulated error beep.`,
      !result.accepted,
    );
  } catch (error) {
    showToast(error.message, true);
  } finally {
    document.querySelectorAll(".action-button").forEach(element => element.disabled = false);
    button.textContent = action === "ADD" ? "A → B   Add" : "B → A   Remove";
  }
}

productsRoot.addEventListener("click", event => {
  const button = event.target.closest("button[data-product]");
  if (button) simulate(button.dataset.product, button.dataset.action, button);
});

document.querySelector("#reset").addEventListener("click", async () => {
  if (!window.confirm("Clear the simulated cart and event history?")) return;
  const result = await api("/api/cart/reset", { method: "POST" });
  renderCart(result.cart);
  renderEvents([]);
  showToast("Prototype cart reset.");
});

refresh().catch(error => {
  statusRoot.className = "status offline";
  statusRoot.innerHTML = "<span></span> Offline";
  showToast(error.message, true);
});
