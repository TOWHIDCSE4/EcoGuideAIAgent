/**
 * ================================================================
 * ECO LIFESTYLE AGENT — Main Frontend JavaScript
 * IBM Watsonx.ai + Flask + Bootstrap
 * ================================================================
 */

"use strict";

// ── State ──────────────────────────────────────────────────────
const State = {
  activePanel: "dashboard",
  theme: localStorage.getItem("eco-theme") || "light",
  isTyping: false,
  habits: [],
  dashboardStats: {},
  sidebarOpen: false,
};

// ── DOM Ready ──────────────────────────────────────────────────
document.addEventListener("DOMContentLoaded", () => {
  applyTheme(State.theme);
  loadDashboard();
  loadHabits();
  initChatInput();
  initCarbonForm();
  initRecycleSearch();
  initHabitForm();
  initSidebar();
  showPanel("dashboard");
  showWelcomeMessage();
});

// ════════════════════════════════════════════════════════════════
// THEME MANAGEMENT
// ════════════════════════════════════════════════════════════════

function applyTheme(theme) {
  State.theme = theme;
  document.documentElement.setAttribute("data-theme", theme);
  localStorage.setItem("eco-theme", theme);
  const icon = document.getElementById("theme-icon");
  if (icon) icon.textContent = theme === "dark" ? "☀️" : "🌙";
}

function toggleTheme() {
  applyTheme(State.theme === "dark" ? "light" : "dark");
}

// ════════════════════════════════════════════════════════════════
// NAVIGATION / PANELS
// ════════════════════════════════════════════════════════════════

function showPanel(panelId) {
  document.querySelectorAll(".panel").forEach(p => p.classList.remove("active"));
  document.querySelectorAll(".nav-item-eco").forEach(n => n.classList.remove("active"));

  const panel = document.getElementById(`panel-${panelId}`);
  if (panel) panel.classList.add("active");

  document.querySelectorAll(`[data-panel="${panelId}"]`).forEach(el =>
    el.classList.add("active")
  );

  State.activePanel = panelId;

  // Load data when panel becomes active
  if (panelId === "dashboard") loadDashboard();
  if (panelId === "habits")    loadHabits();

  // Auto-close sidebar on mobile
  closeSidebar();
}

// ════════════════════════════════════════════════════════════════
// SIDEBAR
// ════════════════════════════════════════════════════════════════

function initSidebar() {
  const overlay = document.getElementById("sidebar-overlay");
  if (overlay) overlay.addEventListener("click", closeSidebar);
}

function toggleSidebar() {
  State.sidebarOpen = !State.sidebarOpen;
  const sidebar  = document.getElementById("sidebar");
  const overlay  = document.getElementById("sidebar-overlay");
  if (sidebar) sidebar.classList.toggle("open", State.sidebarOpen);
  if (overlay) overlay.classList.toggle("show", State.sidebarOpen);
}

function closeSidebar() {
  State.sidebarOpen = false;
  const sidebar  = document.getElementById("sidebar");
  const overlay  = document.getElementById("sidebar-overlay");
  if (sidebar) sidebar.classList.remove("open");
  if (overlay) overlay.classList.remove("show");
}

// ════════════════════════════════════════════════════════════════
// DASHBOARD
// ════════════════════════════════════════════════════════════════

async function loadDashboard() {
  try {
    const data = await apiGet("/api/dashboard-stats");
    State.dashboardStats = data;
    updateStatCards(data);
    animateScoreRing(data.eco_score || 0);

    // Update model info chip
    const modelEl = document.getElementById("model-badge");
    if (modelEl) modelEl.textContent = data.model || "ibm/granite-3-8b-instruct";

    const regionEl = document.getElementById("region-badge");
    if (regionEl) regionEl.textContent = "🌍 " + (data.region || "US");
  } catch (e) {
    console.warn("Dashboard stats load failed:", e);
  }
}

function updateStatCards(data) {
  setText("stat-eco-score",        data.eco_score ?? "—");
  setText("stat-habits-total",     data.habits_total ?? 0);
  setText("stat-habits-done",      data.habits_completed ?? 0);
  setText("stat-chats",            data.chat_sessions ?? 0);
  setText("stat-kb-entries",       data.knowledge_base_entries ?? 0);
}

function animateScoreRing(score) {
  const fill = document.querySelector(".ring-fill");
  const num  = document.getElementById("score-number");
  if (!fill) return;
  const circumference = 377;
  const offset = circumference - (score / 100) * circumference;
  fill.style.strokeDashoffset = offset;
  if (num) {
    let current = 0;
    const step = score / 40;
    const interval = setInterval(() => {
      current = Math.min(current + step, score);
      num.textContent = Math.round(current);
      if (current >= score) clearInterval(interval);
    }, 25);
  }
}

// ════════════════════════════════════════════════════════════════
// CHAT
// ════════════════════════════════════════════════════════════════

function showWelcomeMessage() {
  const welcome = `🌱 **Welcome! I'm EcoGuide**, your AI sustainability assistant powered by IBM Watsonx.ai.

I can help you with:
- 🧮 **Carbon footprint** calculation & reduction tips
- ♻️ **Recycling guidance** for any item
- 💡 **Energy & water** saving strategies
- 🚲 **Sustainable transport** options
- 🥦 **Eco-friendly food** choices
- 🌿 **Local green schemes** & incentives

*Try one of the quick prompts below, or ask me anything about living more sustainably!*

✅ **Quick Win:** Start today by switching to LED bulbs — saves 75% energy vs incandescent.`;
  appendBotMessage(welcome, false, new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }));
}

function initChatInput() {
  const input  = document.getElementById("chat-input");
  const sendBtn = document.getElementById("send-btn");
  if (!input || !sendBtn) return;

  input.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  });
  input.addEventListener("input", () => {
    input.style.height = "auto";
    input.style.height = Math.min(input.scrollHeight, 120) + "px";
    sendBtn.disabled = !input.value.trim();
  });

  sendBtn.disabled = true;
}

async function sendMessage() {
  const input = document.getElementById("chat-input");
  if (!input) return;

  const message = input.value.trim();
  if (!message || State.isTyping) return;

  // Append user bubble
  appendUserMessage(message);
  input.value = "";
  input.style.height = "auto";
  document.getElementById("send-btn").disabled = true;

  // Show typing
  State.isTyping = true;
  showTyping();

  try {
    const data = await apiPost("/api/chat", { message });
    hideTyping();
    State.isTyping = false;

    if (data.error) {
      appendBotMessage("⚠️ " + data.error, false, data.timestamp);
    } else {
      appendBotMessage(data.response, data.rag_used, data.timestamp);
    }

    // Refresh dashboard stats after chat
    setTimeout(loadDashboard, 800);
  } catch (e) {
    hideTyping();
    State.isTyping = false;
    appendBotMessage("⚠️ Network error. Please check your connection and try again.", false, "");
  }
}

function useQuickPrompt(text) {
  const input = document.getElementById("chat-input");
  if (input) {
    input.value = text;
    input.dispatchEvent(new Event("input"));
    showPanel("chat");
    setTimeout(() => sendMessage(), 100);
  }
}

function appendUserMessage(text) {
  const time = new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
  const html = `
    <div class="d-flex justify-content-end">
      <div class="chat-bubble user">
        ${escapeHtml(text)}
        <div class="bubble-meta">${time}</div>
      </div>
    </div>`;
  appendToChat(html);
}

function appendBotMessage(text, ragUsed, time) {
  const ragBadge = ragUsed
    ? `<div class="rag-badge mb-1">📚 Knowledge-enhanced response</div>`
    : "";
  const html = `
    <div class="d-flex">
      <div class="chat-bubble bot">
        ${ragBadge}
        ${markdownToHtml(text)}
        <div class="bubble-meta">${time || ""} · EcoGuide</div>
      </div>
    </div>`;
  appendToChat(html);
}

function appendToChat(html) {
  const container = document.getElementById("chat-messages");
  if (!container) return;
  container.insertAdjacentHTML("beforeend", html);
  container.scrollTop = container.scrollHeight;
}

function showTyping() {
  const html = `
    <div class="d-flex" id="typing-bubble">
      <div class="typing-indicator">
        <span class="typing-dot"></span>
        <span class="typing-dot"></span>
        <span class="typing-dot"></span>
        <span style="font-size:0.8rem; color:var(--text-muted); margin-left:4px;">EcoGuide is thinking...</span>
      </div>
    </div>`;
  appendToChat(html);
  document.getElementById("chat-messages").scrollTop = 999999;
}

function hideTyping() {
  const el = document.getElementById("typing-bubble");
  if (el) el.remove();
}

async function clearChat() {
  if (!confirm("Clear chat history?")) return;
  await apiPost("/api/chat/clear", {});
  const container = document.getElementById("chat-messages");
  if (container) container.innerHTML = "";
  showWelcomeMessage();
  showToast("Chat cleared", "success");
  loadDashboard();
}

// ════════════════════════════════════════════════════════════════
// CARBON FOOTPRINT CALCULATOR
// ════════════════════════════════════════════════════════════════

const ACTIVITIES = {
  transport: [
    { value: "petrol_car",    label: "Petrol / Gasoline Car",  unit: "km" },
    { value: "diesel_car",    label: "Diesel Car",             unit: "km" },
    { value: "electric_car",  label: "Electric Vehicle",       unit: "km" },
    { value: "bus",           label: "Bus",                    unit: "km" },
    { value: "train",         label: "Train / Rail",           unit: "km" },
    { value: "domestic_flight", label: "Domestic Flight",      unit: "km" },
    { value: "longhaul_flight", label: "Long-haul Flight",     unit: "km" },
    { value: "motorcycle",    label: "Motorcycle",             unit: "km" },
  ],
  energy: [
    { value: "electricity_us", label: "Electricity (US Grid)", unit: "kWh" },
    { value: "electricity_uk", label: "Electricity (UK Grid)", unit: "kWh" },
    { value: "electricity_eu", label: "Electricity (EU Grid)", unit: "kWh" },
    { value: "natural_gas",    label: "Natural Gas",           unit: "kWh" },
  ],
  food: [
    { value: "beef",       label: "Beef",           unit: "kg" },
    { value: "lamb",       label: "Lamb / Mutton",  unit: "kg" },
    { value: "pork",       label: "Pork",           unit: "kg" },
    { value: "chicken",    label: "Chicken",        unit: "kg" },
    { value: "fish",       label: "Fish / Seafood", unit: "kg" },
    { value: "cheese",     label: "Cheese",         unit: "kg" },
    { value: "tofu",       label: "Tofu / Soy",     unit: "kg" },
    { value: "lentils",    label: "Lentils / Pulses", unit: "kg" },
    { value: "vegetables", label: "Vegetables",     unit: "kg" },
    { value: "grains",     label: "Grains / Cereals", unit: "kg" },
  ],
};

function initCarbonForm() {
  const catSel = document.getElementById("carbon-category");
  const actSel = document.getElementById("carbon-activity");
  if (!catSel || !actSel) return;

  catSel.addEventListener("change", () => {
    const cat = catSel.value;
    const acts = ACTIVITIES[cat] || [];
    actSel.innerHTML = acts.map(a =>
      `<option value="${a.value}" data-unit="${a.unit}">${a.label}</option>`
    ).join("");
    updateUnitLabel();
  });

  actSel.addEventListener("change", updateUnitLabel);
  catSel.dispatchEvent(new Event("change"));

  document.getElementById("carbon-form")
    ?.addEventListener("submit", async (e) => {
      e.preventDefault();
      await runCarbonCalc();
    });
}

function updateUnitLabel() {
  const actSel  = document.getElementById("carbon-activity");
  const unitLbl = document.getElementById("unit-label");
  if (!actSel || !unitLbl) return;
  const sel = actSel.options[actSel.selectedIndex];
  unitLbl.textContent = sel?.dataset?.unit || "km";
}

async function runCarbonCalc() {
  const cat   = document.getElementById("carbon-category")?.value;
  const act   = document.getElementById("carbon-activity")?.value;
  const val   = parseFloat(document.getElementById("carbon-value")?.value);
  const unit  = document.getElementById("unit-label")?.textContent || "km";

  if (!cat || !act || isNaN(val) || val <= 0) {
    showToast("Please fill in all fields with a valid number.", "error");
    return;
  }

  const btn = document.getElementById("calc-btn");
  if (btn) { btn.disabled = true; btn.textContent = "Calculating..."; }

  try {
    const result = await apiPost("/api/carbon-calculate", {
      category: cat, activity: act, value: val, unit
    });

    displayCarbonResult(result);
  } catch (e) {
    showToast("Calculation failed: " + e.message, "error");
  } finally {
    if (btn) { btn.disabled = false; btn.textContent = "Calculate Impact"; }
  }
}

function displayCarbonResult(r) {
  const out = document.getElementById("carbon-result");
  if (!out) return;

  const eqs = r.equivalents || {};
  const pct = Math.min(100, (r.co2_kg / 50) * 100);

  out.innerHTML = `
    <div class="result-card mt-3">
      <h5 class="fw-700 text-eco mb-3">🌡️ Carbon Impact Results</h5>
      <div class="d-flex align-items-end gap-3 mb-3 flex-wrap">
        <div>
          <div style="font-size:2.5rem;font-weight:800;color:var(--eco-green);line-height:1;">${r.co2_kg}</div>
          <div style="font-size:0.8rem;color:var(--text-muted);">kg CO₂ equivalent</div>
        </div>
        <div style="font-size:1.4rem;color:var(--text-muted);">=</div>
        <div>
          <div style="font-size:1.8rem;font-weight:700;color:var(--eco-teal);line-height:1;">${r.co2_tonnes}</div>
          <div style="font-size:0.8rem;color:var(--text-muted);">tonnes CO₂e</div>
        </div>
      </div>

      <div class="eco-progress mb-3">
        <div class="eco-progress-fill" style="width:${pct}%"></div>
      </div>

      <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:0.75rem;margin-bottom:1.25rem;">
        <div class="eco-alert eco-alert-info" style="flex-direction:column;align-items:flex-start;gap:0.25rem;">
          <strong>🌳 Trees to offset</strong>
          <span style="font-size:1.2rem;font-weight:700;">${eqs.trees_to_offset || 0}</span>
          <span style="font-size:0.75rem;opacity:0.8;">trees growing for 1 year</span>
        </div>
        <div class="eco-alert eco-alert-success" style="flex-direction:column;align-items:flex-start;gap:0.25rem;">
          <strong>🚂 Train equivalent</strong>
          <span style="font-size:1.2rem;font-weight:700;">${eqs.train_km_equivalent || 0} km</span>
          <span style="font-size:0.75rem;opacity:0.8;">same emissions by train</span>
        </div>
        <div class="eco-alert eco-alert-warning" style="flex-direction:column;align-items:flex-start;gap:0.25rem;">
          <strong>📅 Days of avg footprint</strong>
          <span style="font-size:1.2rem;font-weight:700;">${eqs.days_of_avg_footprint || 0}</span>
          <span style="font-size:0.75rem;opacity:0.8;">global avg: 4t/year</span>
        </div>
      </div>

      ${r.ai_insight ? `
      <div style="border-top:1px solid var(--border-color);padding-top:1rem;">
        <div class="rag-badge mb-2">🤖 AI Insight from EcoGuide</div>
        <div style="font-size:0.9rem;line-height:1.7;color:var(--text-secondary);">
          ${markdownToHtml(r.ai_insight)}
        </div>
      </div>` : ""}
    </div>`;
}

// ════════════════════════════════════════════════════════════════
// RECYCLING GUIDE
// ════════════════════════════════════════════════════════════════

function initRecycleSearch() {
  const form = document.getElementById("recycle-form");
  if (form) form.addEventListener("submit", async (e) => {
    e.preventDefault();
    await lookupRecycling();
  });
}

async function lookupRecycling() {
  const input = document.getElementById("recycle-input");
  const item  = input?.value?.trim();
  if (!item) return;

  const btn = document.getElementById("recycle-btn");
  if (btn) { btn.disabled = true; btn.textContent = "Looking up..."; }

  try {
    const data = await apiPost("/api/recycling-guide", { item });
    const out  = document.getElementById("recycle-result");
    if (out) {
      out.innerHTML = `
        <div class="eco-card mt-3">
          <div class="card-header-eco">
            <div class="card-title-eco">♻️ Recycling Guidance: "${escapeHtml(item)}"</div>
          </div>
          <div class="rag-badge mb-2">📚 Knowledge-enhanced guidance</div>
          <div style="line-height:1.8;font-size:0.92rem;">${markdownToHtml(data.guidance)}</div>
        </div>`;
    }
  } catch (e) {
    showToast("Lookup failed: " + e.message, "error");
  } finally {
    if (btn) { btn.disabled = false; btn.textContent = "Find Out How to Recycle"; }
  }
}

function quickRecycle(item) {
  const input = document.getElementById("recycle-input");
  if (input) {
    input.value = item;
    lookupRecycling();
  }
}

// ════════════════════════════════════════════════════════════════
// HABIT TRACKER
// ════════════════════════════════════════════════════════════════

const SUGGESTED_HABITS = [
  "Use a reusable water bottle today 💧",
  "Walk or cycle instead of driving 🚲",
  "Eat a plant-based meal 🥦",
  "Turn off lights when leaving a room 💡",
  "Skip single-use plastic today 🚫",
  "Take a shorter shower ⏱️",
  "Compost food scraps ♻️",
  "Air-dry laundry instead of tumble drying 👕",
  "Buy local & seasonal produce 🥕",
  "Refuse unnecessary packaging 📦",
  "Unplug devices on standby 🔌",
  "Start a wildflower pot or window box 🌸",
];

function initHabitForm() {
  const form = document.getElementById("habit-form");
  if (form) form.addEventListener("submit", async (e) => {
    e.preventDefault();
    await addHabit();
  });

  renderSuggestedHabits();
}

function renderSuggestedHabits() {
  const container = document.getElementById("suggested-habits");
  if (!container) return;
  container.innerHTML = SUGGESTED_HABITS.slice(0, 8).map(h =>
    `<span class="suggested-habit-pill" onclick="addSuggestedHabit('${h.replace(/'/g, "\\'")}')">${h}</span>`
  ).join("");
}

async function addSuggestedHabit(text) {
  const input = document.getElementById("habit-input");
  if (input) {
    input.value = text;
    await addHabit();
  }
}

async function addHabit() {
  const input = document.getElementById("habit-input");
  const text  = input?.value?.trim();
  if (!text) return;

  try {
    const data = await apiPost("/api/habits", { habit: text });
    State.habits.push(data.habit);
    renderHabits();
    if (input) input.value = "";
    showToast("🌱 Eco habit added!", "success");
    loadDashboard();
  } catch (e) {
    showToast("Failed to add habit: " + e.message, "error");
  }
}

async function loadHabits() {
  try {
    const data   = await apiGet("/api/habits");
    State.habits = data.habits || [];
    renderHabits();
  } catch (e) {
    console.warn("Habits load failed:", e);
  }
}

function renderHabits() {
  const container = document.getElementById("habits-list");
  if (!container) return;

  if (!State.habits.length) {
    container.innerHTML = `
      <div class="empty-state">
        <div class="empty-icon">🌱</div>
        <p>No eco habits yet. Add your first one above!</p>
      </div>`;
    return;
  }

  const completedCount = State.habits.filter(h => h.completed).length;
  const pct = Math.round((completedCount / State.habits.length) * 100);

  container.innerHTML = `
    <div class="d-flex justify-content-between align-items-center mb-2">
      <span style="font-size:0.85rem;color:var(--text-muted);">${completedCount} / ${State.habits.length} completed today</span>
      <span class="text-eco fw-700">${pct}%</span>
    </div>
    <div class="eco-progress mb-3">
      <div class="eco-progress-fill" style="width:${pct}%"></div>
    </div>` +
    State.habits.map(h => `
      <div class="habit-item ${h.completed ? "completed" : ""}" id="habit-${h.id}">
        <button class="habit-check ${h.completed ? "checked" : ""}"
                onclick="toggleHabit(${h.id})">
          ${h.completed ? "✓" : ""}
        </button>
        <span class="habit-text">${escapeHtml(h.text)}</span>
        ${h.streak > 0 ? `<span class="habit-streak">🔥 ${h.streak}</span>` : ""}
        <button class="habit-delete" onclick="deleteHabit(${h.id})" title="Delete habit">✕</button>
      </div>`
    ).join("");
}

async function toggleHabit(id) {
  const habit = State.habits.find(h => h.id === id);
  if (!habit) return;
  const newState = !habit.completed;

  try {
    await apiPatch(`/api/habits/${id}`, { completed: newState });
    habit.completed = newState;
    if (newState) habit.streak = (habit.streak || 0) + 1;
    renderHabits();
    if (newState) showToast("✅ Habit completed! Great work!", "success");
    setTimeout(loadDashboard, 500);
  } catch (e) {
    showToast("Update failed", "error");
  }
}

async function deleteHabit(id) {
  try {
    await apiDelete(`/api/habits/${id}`);
    State.habits = State.habits.filter(h => h.id !== id);
    renderHabits();
    loadDashboard();
  } catch (e) {
    showToast("Delete failed", "error");
  }
}

// ════════════════════════════════════════════════════════════════
// GREEN PRODUCTS
// ════════════════════════════════════════════════════════════════

const GREEN_PRODUCTS = [
  {
    icon: "🌞",
    name: "Solar Phone Charger",
    category: "Electronics",
    description: "Harness solar energy to charge devices on the go. Eliminates phantom loads.",
    certs: ["energy-star"],
    impact: "Saves ~10 kg CO₂/year",
  },
  {
    icon: "💧",
    name: "Low-Flow Showerhead",
    category: "Home",
    description: "Reduces water use by 40% while maintaining pressure. Easy DIY install.",
    certs: ["watersense"],
    impact: "Saves 15,000 L water/year",
  },
  {
    icon: "🧴",
    name: "Refillable Cleaning Products",
    category: "Household",
    description: "Concentrated tablets + reusable bottle. Eliminates single-use plastic.",
    certs: ["b-corp"],
    impact: "Saves 10 plastic bottles/month",
  },
  {
    icon: "🛒",
    name: "Organic Cotton Tote Bag",
    category: "Fashion",
    description: "GOTS-certified organic cotton. Replaces 500+ plastic bags per year.",
    certs: ["gots", "organic"],
    impact: "Avoids 2 kg plastic/year",
  },
  {
    icon: "💡",
    name: "Smart LED Bulbs",
    category: "Lighting",
    description: "Uses 75% less energy, lasts 25x longer. Smart scheduling reduces waste.",
    certs: ["energy-star"],
    impact: "Saves $75 electricity/year",
  },
  {
    icon: "🍃",
    name: "Bamboo Toothbrush",
    category: "Personal Care",
    description: "FSC-certified bamboo handle, compostable. Replace every 3 months.",
    certs: ["fsc"],
    impact: "Removes 4 plastic brushes/year",
  },
  {
    icon: "🎒",
    name: "Recycled PET Backpack",
    category: "Fashion",
    description: "Made from 100% post-consumer plastic bottles. Durable and waterproof.",
    certs: ["b-corp"],
    impact: "30 bottles diverted from landfill",
  },
  {
    icon: "🫙",
    name: "Beeswax Food Wraps",
    category: "Kitchen",
    description: "Reusable, compostable alternative to cling film. Lasts 12+ months.",
    certs: ["organic", "fairtrade"],
    impact: "Saves 4m cling film/year",
  },
];

const CERT_LABELS = {
  "fsc":        { label: "FSC",         cls: "fsc" },
  "energy-star":{ label: "Energy Star", cls: "star" },
  "watersense": { label: "WaterSense",  cls: "fsc" },
  "fairtrade":  { label: "Fair Trade",  cls: "fairtrade" },
  "organic":    { label: "Organic",     cls: "organic" },
  "gots":       { label: "GOTS",        cls: "organic" },
  "b-corp":     { label: "B Corp",      cls: "star" },
};

function renderProducts(filter = "all") {
  const container = document.getElementById("products-grid");
  if (!container) return;

  const filtered = filter === "all"
    ? GREEN_PRODUCTS
    : GREEN_PRODUCTS.filter(p => p.category.toLowerCase() === filter.toLowerCase());

  container.innerHTML = filtered.map(p => `
    <div class="product-card">
      <div class="product-card-header">${p.icon}</div>
      <div class="product-card-body">
        <div class="product-name">${p.name}</div>
        <div style="font-size:0.75rem;color:var(--text-muted);margin-bottom:0.4rem;">${p.category}</div>
        <div style="font-size:0.85rem;color:var(--text-secondary);margin-bottom:0.6rem;line-height:1.5;">${p.description}</div>
        <div class="product-cert">
          ${p.certs.map(c => {
            const cert = CERT_LABELS[c] || { label: c, cls: "fsc" };
            return `<span class="cert-badge ${cert.cls}">${cert.label}</span>`;
          }).join("")}
        </div>
        <div style="font-size:0.8rem;color:var(--eco-green);font-weight:600;margin-top:0.4rem;">
          🌱 ${p.impact}
        </div>
      </div>
    </div>`
  ).join("");
}

function filterProducts(category) {
  document.querySelectorAll(".product-filter-btn").forEach(b =>
    b.classList.toggle("active", b.dataset.filter === category)
  );
  renderProducts(category);
}

// ════════════════════════════════════════════════════════════════
// LOCAL ECO SCHEMES
// ════════════════════════════════════════════════════════════════

const ECO_SCHEMES = [
  {
    region: "US",
    title: "ENERGY STAR Rebates Programme",
    type: "Energy",
    description: "Get rebates on qualifying ENERGY STAR certified appliances, heating systems, and insulation. Up to $3,200 tax credit under Inflation Reduction Act.",
    link: "https://www.energystar.gov/rebate-finder",
  },
  {
    region: "US",
    title: "Database of State Incentives for Renewables (DSIRE)",
    type: "Renewable Energy",
    description: "Comprehensive database of state, local, utility, and federal incentives for renewable energy and energy efficiency.",
    link: "https://www.dsireusa.org",
  },
  {
    region: "UK",
    title: "Boiler Upgrade Scheme (BUS)",
    type: "Heating",
    description: "£7,500 grant for air source heat pump. £7,500 for ground source. Replaces gas boiler. Apply through certified MCS installers.",
    link: "https://www.gov.uk/apply-boiler-upgrade-scheme",
  },
  {
    region: "UK",
    title: "ECO4 Home Insulation Scheme",
    type: "Insulation",
    description: "Free insulation (loft, cavity wall) for low-income households. Also smart heating controls. Contact your energy supplier.",
    link: "https://www.gov.uk/energy-company-obligation",
  },
  {
    region: "EU",
    title: "EU Green Deal — Renovation Wave",
    type: "Buildings",
    description: "Target to renovate 35 million buildings by 2030. Member states offer national grants. Check your country's energy agency.",
    link: "https://ec.europa.eu/growth/industry/sustainability/green-deal-industrial-plan_en",
  },
  {
    region: "Global",
    title: "Too Good To Go — Food Waste App",
    type: "Food Waste",
    description: "App that lets restaurants/cafes sell surplus food at reduced price. Available in 17+ countries. Download free.",
    link: "https://toogoodtogo.com",
  },
  {
    region: "Global",
    title: "iNaturalist — Citizen Science",
    type: "Biodiversity",
    description: "Record plant and animal sightings to contribute to global biodiversity data. Join local bioblitzes.",
    link: "https://www.inaturalist.org",
  },
  {
    region: "Global",
    title: "Repair Café Network",
    type: "Zero Waste",
    description: "Free community repair workshops to fix electronics, clothing, bikes. 3,000+ locations worldwide. Find your nearest one.",
    link: "https://www.repaircafe.org",
  },
];

function renderSchemes(filter = "all") {
  const container = document.getElementById("schemes-list");
  if (!container) return;

  const filtered = filter === "all"
    ? ECO_SCHEMES
    : ECO_SCHEMES.filter(s => s.region === filter);

  container.innerHTML = filtered.map(s => `
    <div class="scheme-card">
      <div class="d-flex justify-content-between align-items-start gap-2 mb-1 flex-wrap">
        <div class="scheme-card-title">${s.title}</div>
        <div style="display:flex;gap:0.4rem;flex-shrink:0;">
          <span class="cert-badge fsc" style="font-size:0.7rem;">${s.type}</span>
          <span class="cert-badge star" style="font-size:0.7rem;">${s.region}</span>
        </div>
      </div>
      <div class="scheme-card-desc">${s.description}</div>
      <a href="${s.link}" target="_blank" rel="noopener" class="btn-eco btn-eco-outline mt-2" style="font-size:0.8rem;padding:0.35rem 0.8rem;">
        Learn More →
      </a>
    </div>`
  ).join("");
}

function filterSchemes(region) {
  document.querySelectorAll(".scheme-filter-btn").forEach(b =>
    b.classList.toggle("active", b.dataset.region === region)
  );
  renderSchemes(region);
}

// ════════════════════════════════════════════════════════════════
// API HELPERS
// ════════════════════════════════════════════════════════════════

async function apiGet(url) {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

async function apiPost(url, body) {
  const res = await fetch(url, {
    method:  "POST",
    headers: { "Content-Type": "application/json" },
    body:    JSON.stringify(body),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.error || `HTTP ${res.status}`);
  }
  return res.json();
}

async function apiPatch(url, body) {
  const res = await fetch(url, {
    method:  "PATCH",
    headers: { "Content-Type": "application/json" },
    body:    JSON.stringify(body),
  });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

async function apiDelete(url) {
  const res = await fetch(url, { method: "DELETE" });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

// ════════════════════════════════════════════════════════════════
// UTILITIES
// ════════════════════════════════════════════════════════════════

function setText(id, value) {
  const el = document.getElementById(id);
  if (el) el.textContent = value;
}

function escapeHtml(text) {
  return String(text)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function markdownToHtml(text) {
  if (!text) return "";
  return text
    .replace(/\*\*(.+?)\*\*/g,       "<strong>$1</strong>")
    .replace(/\*(.+?)\*/g,            "<em>$1</em>")
    .replace(/`(.+?)`/g,              "<code>$1</code>")
    .replace(/^### (.+)$/gm,          "<h6 class='mt-2 mb-1'>$1</h6>")
    .replace(/^## (.+)$/gm,           "<h5 class='mt-2 mb-1'>$1</h5>")
    .replace(/^# (.+)$/gm,            "<h4 class='mt-2 mb-1'>$1</h4>")
    .replace(/^\d+\. (.+)$/gm,        "<li>$1</li>")
    .replace(/^[-•] (.+)$/gm,         "<li>$1</li>")
    .replace(/(<li>.*<\/li>)/s,       "<ul>$1</ul>")
    .replace(/✅ (.+?)$/gm,           "<div class='eco-alert eco-alert-success mt-2'>✅ $1</div>")
    .replace(/⚠️ (.+?)$/gm,          "<div class='eco-alert eco-alert-warning mt-2'>⚠️ $1</div>")
    .replace(/\n\n/g,                 "<br><br>")
    .replace(/\n/g,                   "<br>");
}

function showToast(message, type = "success") {
  const container = document.getElementById("toast-container");
  if (!container) return;

  const toast = document.createElement("div");
  toast.className = `toast-eco ${type}`;
  toast.innerHTML = `${type === "success" ? "✅" : "⚠️"} ${escapeHtml(message)}`;
  container.appendChild(toast);

  setTimeout(() => toast.remove(), 3500);
}

// Initialise products and schemes on page load
document.addEventListener("DOMContentLoaded", () => {
  renderProducts();
  renderSchemes();
});
