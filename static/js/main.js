/* =========================================================================
   WanderScore — main.js
   Handles: view routing, theme, API calls, quiz flow, explore/filter grid,
   NLP search, compare, favorites & recently-viewed (localStorage), modal,
   toasts. No frameworks — plain DOM + fetch.
   ========================================================================= */

(() => {
  "use strict";

  /* ----------------------------- State ----------------------------- */

  const state = {
    view: "home",
    allDestinationsCache: null, // populated lazily for compare dropdowns
    filtersMeta: null,
    favorites: loadJSON("ws_favorites", []),
    recentlyViewed: loadJSON("ws_recent", []),
    compareSelectionSeed: null,
    quiz: {
      step: 0,
      totalSteps: 6,
      answers: {
        budget: 25000,
        days: 3,
        month: null,
        destination_type: null,
        companions: null,
        activities: [],
      },
    },
    savedTab: "favorites",
  };

  const TYPE_EMOJI = {
    Beach: "🏖️", "Hill Station": "⛰️", Adventure: "🧗", Historical: "🏛️",
    Wildlife: "🐅", City: "🏙️", Spiritual: "🛕",
  };

  const MONTH_NAMES = ["January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December"];

  const COMPANION_OPTIONS = [
    { value: "solo", label: "Solo", emoji: "🎒" },
    { value: "couple", label: "Couple", emoji: "💞" },
    { value: "family", label: "Family", emoji: "👨‍👩‍👧" },
    { value: "friends", label: "Friends", emoji: "🧑‍🤝‍🧑" },
  ];

  const ACTIVITY_OPTIONS = [
    "Trekking", "Snorkeling", "Scuba Diving", "Camping", "Shopping",
    "Temple Visits", "Jungle Safari", "River Rafting", "Nightlife",
    "Photography", "Yoga Sessions", "Heritage Walks",
  ];

  /* ----------------------------- Utilities ----------------------------- */

  function $(sel, root = document) { return root.querySelector(sel); }
  function $all(sel, root = document) { return Array.from(root.querySelectorAll(sel)); }

  function loadJSON(key, fallback) {
    try {
      const raw = localStorage.getItem(key);
      return raw ? JSON.parse(raw) : fallback;
    } catch { return fallback; }
  }
  function saveJSON(key, value) {
    try { localStorage.setItem(key, JSON.stringify(value)); } catch { /* storage unavailable */ }
  }

  function formatINR(amount) {
    return "₹" + Number(amount).toLocaleString("en-IN");
  }

  function escapeHTML(str) {
    const div = document.createElement("div");
    div.textContent = str ?? "";
    return div.innerHTML;
  }

  function showToast(message, type = "info") {
    const container = $("#toastContainer");
    const toast = document.createElement("div");
    toast.className = "toast";
    const icon = type === "error" ? "⚠️" : type === "success" ? "✅" : "ℹ️";
    toast.innerHTML = `<span>${icon}</span><span>${escapeHTML(message)}</span>`;
    container.appendChild(toast);
    setTimeout(() => toast.remove(), 3400);
  }

  async function apiGet(url) {
    const res = await fetch(url);
    const json = await res.json();
    if (!res.ok || json.success === false) throw new Error(json.error || "Request failed");
    return json;
  }

  async function apiPost(url, body) {
    const res = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    const json = await res.json();
    if (!res.ok || json.success === false) throw new Error(json.error || "Request failed");
    return json;
  }

  function loadingHTML(count = 6) {
    return `<div class="loading-state" style="grid-column:1/-1;">
      <div class="compass-spinner"></div>
      <p>Charting the atlas…</p>
    </div>`;
  }

  function emptyHTML(title, sub) {
    return `<div class="empty-state" style="grid-column:1/-1;">
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><circle cx="11" cy="11" r="7"/><path d="m21 21-4.3-4.3"/></svg>
      <h3>${escapeHTML(title)}</h3>
      <p>${escapeHTML(sub || "")}</p>
    </div>`;
  }

  /* ----------------------------- Navigation / Views ----------------------------- */

  function setView(viewName) {
    state.view = viewName;
    $all(".view-panel").forEach(p => p.classList.remove("active"));
    $(`#view-${viewName}`)?.classList.add("active");
    $all(".nav-link").forEach(l => l.classList.toggle("active", l.dataset.nav === viewName));
    $("#navLinks").classList.remove("open");
    window.scrollTo({ top: 0, behavior: "smooth" });

    if (viewName === "explore" && !state._exploreLoaded) { loadExplore(); state._exploreLoaded = true; }
    if (viewName === "quiz" && !state._quizInit) { initQuiz(); state._quizInit = true; }
    if (viewName === "compare" && !state._compareInit) { initCompare(); state._compareInit = true; }
    if (viewName === "saved") { renderSaved(); }
  }

  function bindNav() {
    document.body.addEventListener("click", (e) => {
      const trigger = e.target.closest("[data-nav]");
      if (trigger) {
        e.preventDefault();
        setView(trigger.dataset.nav);
      }
    });
    $("#hamburgerBtn").addEventListener("click", () => $("#navLinks").classList.toggle("open"));
  }

  /* ----------------------------- Theme ----------------------------- */

  function initTheme() {
    const saved = localStorage.getItem("ws_theme") || "light";
    document.documentElement.setAttribute("data-theme", saved);
    updateThemeIcon(saved);
    $("#themeToggleBtn").addEventListener("click", () => {
      const current = document.documentElement.getAttribute("data-theme");
      const next = current === "dark" ? "light" : "dark";
      document.documentElement.setAttribute("data-theme", next);
      localStorage.setItem("ws_theme", next);
      updateThemeIcon(next);
    });
  }

  function updateThemeIcon(theme) {
    $("#themeIconSun").classList.toggle("hidden", theme === "dark");
    $("#themeIconMoon").classList.toggle("hidden", theme !== "dark");
  }

  /* ----------------------------- Card rendering ----------------------------- */

  function destinationCard(dest, opts = {}) {
    const isFav = state.favorites.includes(dest.id);
    const scoreBlock = dest.match_score !== undefined ? `
      <div class="match-bar-wrap">
        <div class="match-bar"><div class="match-bar-fill" style="width:${dest.match_score}%"></div></div>
        <span class="match-score">${dest.match_score}% match</span>
      </div>` : "";

    return `
    <article class="dest-card" data-id="${dest.id}">
      <div class="dest-card-media">
        <img src="${dest.image_url}" alt="${escapeHTML(dest.name)}" loading="lazy"
             onerror="this.onerror=null;this.src='https://picsum.photos/seed/${dest.id}/640/480';">
        <button class="fav-toggle ${isFav ? "active" : ""}" data-fav-toggle="${dest.id}" aria-label="Toggle favorite">
          <svg viewBox="0 0 24 24" fill="${isFav ? "currentColor" : "none"}" stroke="currentColor" stroke-width="2"><path d="M20.8 4.6a5.5 5.5 0 0 0-7.8 0L12 5.6l-1-1a5.5 5.5 0 0 0-7.8 7.8l1 1L12 21l7.8-7.6 1-1a5.5 5.5 0 0 0 0-7.8Z"/></svg>
        </button>
        <div class="stamp"><b>★ ${dest.rating}</b>rated</div>
        <span class="type-tag">${TYPE_EMOJI[dest.destination_type] || ""} ${escapeHTML(dest.destination_type)}</span>
      </div>
      <div class="dest-card-body">
        <div class="dest-card-title">
          <h3>${escapeHTML(dest.name)}</h3>
        </div>
        <div class="dest-card-loc">${escapeHTML(dest.city)}, ${escapeHTML(dest.state)}, ${escapeHTML(dest.country)}</div>
        <p class="dest-card-desc">${escapeHTML(dest.description)}</p>
        <div class="dest-card-meta">
          <span>💰 ${formatINR(dest.budget_inr)}</span>
          <span>📅 ${escapeHTML(dest.best_season)}</span>
          <span>🕓 ${dest.duration_days} days</span>
        </div>
        ${scoreBlock}
        <div class="dest-card-actions">
          <button class="btn btn-secondary btn-sm" data-view-detail="${dest.id}">Details</button>
          <button class="btn btn-primary btn-sm" data-add-compare="${dest.id}">${opts.compareLabel || "Compare"}</button>
        </div>
      </div>
    </article>`;
  }

  function renderCardsInto(containerSel, destinations, opts = {}) {
    const container = $(containerSel);
    if (!destinations.length) {
      container.innerHTML = emptyHTML(opts.emptyTitle || "No destinations found", opts.emptySub || "Try adjusting your filters or search.");
      return;
    }
    container.innerHTML = destinations.map(d => destinationCard(d, opts)).join("");
  }

  function bindCardEvents(root = document) {
    root.addEventListener("click", async (e) => {
      const favBtn = e.target.closest("[data-fav-toggle]");
      if (favBtn) { toggleFavorite(parseInt(favBtn.dataset.favToggle, 10)); return; }

      const detailBtn = e.target.closest("[data-view-detail]");
      if (detailBtn) { openDetail(parseInt(detailBtn.dataset.viewDetail, 10)); return; }

      const compareBtn = e.target.closest("[data-add-compare]");
      if (compareBtn) { sendToCompare(parseInt(compareBtn.dataset.addCompare, 10)); return; }

      const card = e.target.closest(".dest-card");
      if (card && !e.target.closest("button")) { openDetail(parseInt(card.dataset.id, 10)); }
    });
  }

  function refreshFavoriteButtons() {
    $all("[data-fav-toggle]").forEach(btn => {
      const id = parseInt(btn.dataset.favToggle, 10);
      const active = state.favorites.includes(id);
      btn.classList.toggle("active", active);
      btn.querySelector("svg").setAttribute("fill", active ? "currentColor" : "none");
    });
    const badge = $("#favCountBadge");
    if (state.favorites.length) {
      badge.textContent = state.favorites.length;
      badge.classList.remove("hidden");
    } else badge.classList.add("hidden");
  }

  function toggleFavorite(id) {
    const idx = state.favorites.indexOf(id);
    if (idx === -1) {
      state.favorites.push(id);
      showToast("Added to favorites", "success");
    } else {
      state.favorites.splice(idx, 1);
      showToast("Removed from favorites");
    }
    saveJSON("ws_favorites", state.favorites);
    refreshFavoriteButtons();
    if (state.view === "saved" && state.savedTab === "favorites") renderSaved();
  }

  function sendToCompare(id) {
    state.compareSelectionSeed = id;
    setView("compare");
    showToast("Pick a second destination to compare");
  }

  /* ----------------------------- Home ----------------------------- */

  async function loadHome() {
    try {
      const { data } = await apiGet("/api/destinations?limit=6");
      renderCardsInto("#homeTopGrid", data);
    } catch (err) {
      $("#homeTopGrid").innerHTML = emptyHTML("Couldn't load destinations", err.message);
    }
  }

  /* ----------------------------- Explore ----------------------------- */

  async function loadFilterMeta() {
    if (state.filtersMeta) return state.filtersMeta;
    const { data } = await apiGet("/api/filters");
    state.filtersMeta = data;
    populateSelect("#filterType", data.destination_types);
    populateSelect("#filterState", data.states);
    populateSelect("#filterCountry", data.countries);
    return data;
  }

  function populateSelect(sel, values) {
    const el = $(sel);
    values.forEach(v => {
      const opt = document.createElement("option");
      opt.value = v; opt.textContent = v;
      el.appendChild(opt);
    });
  }

  async function loadExplore() {
    await loadFilterMeta();
    await applyExploreFilters();
  }

  async function applyExploreFilters() {
    $("#exploreResults").innerHTML = loadingHTML();
    const params = new URLSearchParams();
    const budget = $("#filterBudget").value;
    const type = $("#filterType").value;
    const state_ = $("#filterState").value;
    const country = $("#filterCountry").value;
    const name = $("#filterName").value.trim();

    try {
      let data;
      if (name) {
        const res = await apiGet(`/api/search?q=${encodeURIComponent(name)}`);
        data = res.data;
      } else {
        if (budget) params.set("budget_max", budget);
        if (type) params.set("type", type);
        if (state_) params.set("state", state_);
        if (country) params.set("country", country);
        const res = await apiGet(`/api/destinations?${params.toString()}`);
        data = res.data;
      }
      $("#exploreCount").textContent = data.length;
      renderCardsInto("#exploreResults", data);
    } catch (err) {
      $("#exploreResults").innerHTML = emptyHTML("Something went wrong", err.message);
    }
  }

  function bindExplore() {
    $("#applyFiltersBtn").addEventListener("click", () => { hideNlpBanner(); applyExploreFilters(); });
    $("#filterName").addEventListener("keydown", (e) => { if (e.key === "Enter") { hideNlpBanner(); applyExploreFilters(); } });
    $("#nlpBannerClear").addEventListener("click", () => {
      hideNlpBanner();
      $("#filterName").value = "";
      applyExploreFilters();
    });
  }

  function hideNlpBanner() { $("#nlpBanner").classList.add("hidden"); }

  /* ----------------------------- Natural language search ----------------------------- */

  async function runNlpSearch(query) {
    if (!query.trim()) return;
    setView("explore");
    $("#exploreResults").innerHTML = loadingHTML();
    try {
      const res = await apiPost("/api/nlp-search", { query });
      const p = res.parsed_query;
      const parts = [];
      if (p.destination_type) parts.push(`type: ${p.destination_type}`);
      if (p.budget) parts.push(`budget ≤ ${formatINR(p.budget)}`);
      if (p.month) parts.push(`month: ${p.month}`);
      if (p.companions) parts.push(`for: ${p.companions}`);
      if (p.days) parts.push(`~${p.days} days`);
      if (p.states) parts.push(`region: ${p.states.join(", ")}`);

      $("#nlpBannerText").innerHTML = `Understood as <strong>${parts.join(" · ") || "a general search"}</strong> — showing ${res.count} best matches for “${escapeHTML(query)}”.`;
      $("#nlpBanner").classList.remove("hidden");
      $("#exploreCount").textContent = res.count;
      renderCardsInto("#exploreResults", res.data, { emptyTitle: "No matches for that search", emptySub: "Try rephrasing, e.g. 'beach trip under 30000' or 'family vacation in December'." });
    } catch (err) {
      $("#exploreResults").innerHTML = emptyHTML("Search failed", err.message);
    }
  }

  function bindHeroSearch() {
    $("#heroSearchBtn").addEventListener("click", () => runNlpSearch($("#heroSearchInput").value));
    $("#heroSearchInput").addEventListener("keydown", (e) => { if (e.key === "Enter") runNlpSearch(e.target.value); });
  }

  /* ----------------------------- Quiz ----------------------------- */

  function initQuiz() {
    renderQuizStep();
    $("#quizNextBtn").addEventListener("click", onQuizNext);
    $("#quizPrevBtn").addEventListener("click", onQuizPrev);
    $("#quizRetakeBtn").addEventListener("click", () => {
      state.quiz.step = 0;
      state.quiz.answers = { budget: 25000, days: 3, month: null, destination_type: null, companions: null, activities: [] };
      $("#quizResultsWrap").classList.add("hidden");
      $("#quizShell").classList.remove("hidden");
      renderQuizStep();
    });
  }

  const QUIZ_STEPS = [
    { key: "budget", label: "Step 1 of 6", title: "What's your budget per person?" },
    { key: "days", label: "Step 2 of 6", title: "How many days can you travel for?" },
    { key: "month", label: "Step 3 of 6", title: "Which month are you planning to travel?" },
    { key: "destination_type", label: "Step 4 of 6", title: "What kind of destination excites you?" },
    { key: "companions", label: "Step 5 of 6", title: "Who's coming with you?" },
    { key: "activities", label: "Step 6 of 6", title: "Pick a few activities you enjoy" },
  ];

  function renderQuizStep() {
    const step = QUIZ_STEPS[state.quiz.step];
    $("#quizProgressFill").style.width = `${((state.quiz.step + 1) / QUIZ_STEPS.length) * 100}%`;
    $("#quizPrevBtn").disabled = state.quiz.step === 0;
    $("#quizNextBtn").textContent = state.quiz.step === QUIZ_STEPS.length - 1 ? "See my matches →" : "Next →";

    let bodyHTML = `<div class="quiz-step-label">${step.label}</div><h3 class="quiz-question">${step.title}</h3>`;

    if (step.key === "budget") {
      bodyHTML += `
        <div class="quiz-slider-row">
          <input type="range" id="quizBudgetRange" min="5000" max="200000" step="1000" value="${state.quiz.answers.budget}">
          <div class="quiz-slider-value" id="quizBudgetValue">${formatINR(state.quiz.answers.budget)}</div>
        </div>`;
    } else if (step.key === "days") {
      bodyHTML += `
        <div class="quiz-slider-row">
          <input type="range" id="quizDaysRange" min="1" max="14" step="1" value="${state.quiz.answers.days}">
          <div class="quiz-slider-value" id="quizDaysValue">${state.quiz.answers.days} day${state.quiz.answers.days > 1 ? "s" : ""}</div>
        </div>`;
    } else if (step.key === "month") {
      bodyHTML += `<div class="option-grid" style="grid-template-columns:repeat(3,1fr);">` +
        MONTH_NAMES.map(m => `<button class="option-card ${state.quiz.answers.month === m ? "selected" : ""}" data-quiz-value="${m}">${m}</button>`).join("") +
        `</div>`;
    } else if (step.key === "destination_type") {
      bodyHTML += `<div class="option-grid">` +
        Object.keys(TYPE_EMOJI).map(t => `<button class="option-card ${state.quiz.answers.destination_type === t ? "selected" : ""}" data-quiz-value="${t}"><span class="opt-emoji">${TYPE_EMOJI[t]}</span>${t}</button>`).join("") +
        `</div>`;
    } else if (step.key === "companions") {
      bodyHTML += `<div class="option-grid">` +
        COMPANION_OPTIONS.map(c => `<button class="option-card ${state.quiz.answers.companions === c.value ? "selected" : ""}" data-quiz-value="${c.value}"><span class="opt-emoji">${c.emoji}</span>${c.label}</button>`).join("") +
        `</div>`;
    } else if (step.key === "activities") {
      bodyHTML += `<div class="option-grid" style="grid-template-columns:repeat(3,1fr);">` +
        ACTIVITY_OPTIONS.map(a => `<button class="option-card ${state.quiz.answers.activities.includes(a) ? "selected" : ""}" data-quiz-multi="${a}" style="font-size:0.82rem;padding:12px;">${a}</button>`).join("") +
        `</div><p style="font-size:0.78rem;color:var(--color-ink-soft);margin-top:6px;">Select any that apply — optional.</p>`;
    }

    $("#quizBody").innerHTML = bodyHTML;
    bindQuizStepEvents(step.key);
  }

  function bindQuizStepEvents(key) {
    if (key === "budget") {
      const range = $("#quizBudgetRange");
      range.addEventListener("input", (e) => {
        state.quiz.answers.budget = parseInt(e.target.value, 10);
        $("#quizBudgetValue").textContent = formatINR(state.quiz.answers.budget);
      });
    } else if (key === "days") {
      const range = $("#quizDaysRange");
      range.addEventListener("input", (e) => {
        state.quiz.answers.days = parseInt(e.target.value, 10);
        $("#quizDaysValue").textContent = `${state.quiz.answers.days} day${state.quiz.answers.days > 1 ? "s" : ""}`;
      });
    } else if (key === "activities") {
      $all("[data-quiz-multi]").forEach(btn => {
        btn.addEventListener("click", () => {
          const val = btn.dataset.quizMulti;
          const idx = state.quiz.answers.activities.indexOf(val);
          if (idx === -1) state.quiz.answers.activities.push(val); else state.quiz.answers.activities.splice(idx, 1);
          btn.classList.toggle("selected");
        });
      });
    } else {
      $all("[data-quiz-value]").forEach(btn => {
        btn.addEventListener("click", () => {
          state.quiz.answers[key] = btn.dataset.quizValue;
          $all("[data-quiz-value]").forEach(b => b.classList.remove("selected"));
          btn.classList.add("selected");
        });
      });
    }
  }

  function onQuizPrev() {
    if (state.quiz.step > 0) { state.quiz.step -= 1; renderQuizStep(); }
  }

  async function onQuizNext() {
    const step = QUIZ_STEPS[state.quiz.step];
    const required = ["month", "destination_type", "companions"];
    if (required.includes(step.key) && !state.quiz.answers[step.key]) {
      showToast("Please pick an option to continue", "error");
      return;
    }
    if (state.quiz.step < QUIZ_STEPS.length - 1) {
      state.quiz.step += 1;
      renderQuizStep();
    } else {
      await submitQuiz();
    }
  }

  async function submitQuiz() {
    $("#quizResultsWrap").classList.remove("hidden");
    $("#quizResultsGrid").innerHTML = loadingHTML();
    $("#quizResultsWrap").scrollIntoView({ behavior: "smooth" });
    try {
      const res = await apiPost("/api/recommend", state.quiz.answers);
      $("#quizShell").classList.add("hidden");
      renderCardsInto("#quizResultsGrid", res.data, { emptyTitle: "No strong matches found", emptySub: "Try widening your budget or dates." });
    } catch (err) {
      $("#quizResultsGrid").innerHTML = emptyHTML("Couldn't generate recommendations", err.message);
    }
  }

  /* ----------------------------- Compare ----------------------------- */

  async function ensureAllDestinationsCache() {
    if (state.allDestinationsCache) return state.allDestinationsCache;
    const { data } = await apiGet("/api/destinations?limit=500");
    state.allDestinationsCache = data;
    return data;
  }

  async function initCompare() {
    const all = await ensureAllDestinationsCache();
    const options = all.slice().sort((a, b) => a.name.localeCompare(b.name))
      .map(d => `<option value="${d.id}">${escapeHTML(d.name)} — ${escapeHTML(d.country)}</option>`).join("");
    $("#compareSelect1").innerHTML = `<option value="">Select a destination…</option>` + options;
    $("#compareSelect2").innerHTML = `<option value="">Select a destination…</option>` + options;

    if (state.compareSelectionSeed) {
      $("#compareSelect1").value = state.compareSelectionSeed;
      state.compareSelectionSeed = null;
    }

    $("#compareBtn").addEventListener("click", runCompare);
  }

  async function runCompare() {
    const id1 = $("#compareSelect1").value;
    const id2 = $("#compareSelect2").value;
    if (!id1 || !id2) { showToast("Pick two destinations to compare", "error"); return; }
    if (id1 === id2) { showToast("Pick two different destinations", "error"); return; }

    $("#compareOutput").innerHTML = loadingHTML();
    try {
      const { data } = await apiPost("/api/compare", { id1: parseInt(id1, 10), id2: parseInt(id2, 10) });
      renderCompareTable(data.destination_1, data.destination_2);
    } catch (err) {
      $("#compareOutput").innerHTML = emptyHTML("Couldn't compare", err.message);
    }
  }

  function renderCompareTable(a, b) {
    const rows = [
      ["Rating", `★ ${a.rating}`, `★ ${b.rating}`, a.rating - b.rating],
      ["Estimated budget", formatINR(a.budget_inr), formatINR(b.budget_inr), b.budget_inr - a.budget_inr],
      ["Best season", a.best_season, b.best_season, 0],
      ["Duration", `${a.duration_days} days`, `${b.duration_days} days`, 0],
      ["Type", a.destination_type, b.destination_type, 0],
      ["Location", `${a.city}, ${a.state}`, `${b.city}, ${b.state}`, 0],
      ["Family friendly", a.family_friendly ? "Yes" : "No", b.family_friendly ? "Yes" : "No", 0],
      ["Couple friendly", a.couple_friendly ? "Yes" : "No", b.couple_friendly ? "Yes" : "No", 0],
      ["Solo friendly", a.solo_friendly ? "Yes" : "No", b.solo_friendly ? "Yes" : "No", 0],
      ["Adventure level", "●".repeat(a.adventure_level) + "○".repeat(5 - a.adventure_level), "●".repeat(b.adventure_level) + "○".repeat(5 - b.adventure_level), a.adventure_level - b.adventure_level],
      ["Top attractions", a.attractions.slice(0, 3).join(", "), b.attractions.slice(0, 3).join(", "), 0],
    ];

    const rowsHTML = rows.map(([label, valA, valB, diff]) => {
      const aWin = diff > 0 && label !== "Estimated budget" ? "compare-winner" : (label === "Estimated budget" && diff > 0 ? "" : "");
      let clsA = "", clsB = "";
      if (label === "Rating" || label === "Adventure level") { clsA = diff > 0 ? "compare-winner" : ""; clsB = diff < 0 ? "compare-winner" : ""; }
      if (label === "Estimated budget") { clsA = diff > 0 ? "compare-winner" : ""; clsB = diff < 0 ? "compare-winner" : ""; }
      return `<tr><th>${label}</th><td class="${clsA}">${valA}</td><td class="${clsB}">${valB}</td></tr>`;
    }).join("");

    $("#compareOutput").innerHTML = `
      <table class="compare-table">
        <thead><tr><th></th><th>${escapeHTML(a.name)}</th><th>${escapeHTML(b.name)}</th></tr></thead>
        <tbody>${rowsHTML}</tbody>
      </table>
      <p style="font-size:0.76rem;color:var(--color-ink-soft);margin-top:10px;">Highlighted values indicate the better option for that factor (higher rating, more affordable, higher adventure level).</p>
    `;
  }

  /* ----------------------------- Saved (favorites + recently viewed) ----------------------------- */

  async function renderSaved() {
    $("#savedTabFavorites").classList.toggle("active", state.savedTab === "favorites");
    $("#savedTabRecent").classList.toggle("active", state.savedTab === "recent");
    $("#savedHeading").textContent = state.savedTab === "favorites" ? "Favorite destinations" : "Recently viewed";

    const ids = state.savedTab === "favorites" ? state.favorites : state.recentlyViewed;
    if (!ids.length) {
      renderCardsInto("#savedGrid", [], {
        emptyTitle: state.savedTab === "favorites" ? "No favorites yet" : "Nothing viewed yet",
        emptySub: state.savedTab === "favorites" ? "Tap the heart icon on any destination to save it here." : "Destinations you open will show up here.",
      });
      return;
    }
    $("#savedGrid").innerHTML = loadingHTML();
    const all = await ensureAllDestinationsCache();
    const map = new Map(all.map(d => [d.id, d]));
    const ordered = ids.slice().reverse().map(id => map.get(id)).filter(Boolean);
    renderCardsInto("#savedGrid", ordered);
  }

  function bindSavedTabs() {
    $("#savedTabFavorites").addEventListener("click", () => { state.savedTab = "favorites"; renderSaved(); });
    $("#savedTabRecent").addEventListener("click", () => { state.savedTab = "recent"; renderSaved(); });
  }

  /* ----------------------------- Detail modal ----------------------------- */

  async function openDetail(id) {
    const overlay = $("#detailModal");
    overlay.classList.add("active");
    $("#modalPanel").innerHTML = loadingHTML();
    try {
      const { data: d } = await apiGet(`/api/destinations/${id}`);
      pushRecentlyViewed(id);
      const isFav = state.favorites.includes(d.id);

      $("#modalPanel").innerHTML = `
        <button class="icon-btn modal-close" data-close-modal aria-label="Close">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M18 6 6 18M6 6l12 12"/></svg>
        </button>
        <div class="modal-hero">
          <img src="${d.image_url}" alt="${escapeHTML(d.name)}" onerror="this.onerror=null;this.src='https://picsum.photos/seed/${d.id}/640/480';">
          <div class="modal-hero-overlay">
            <div>
              <h2>${escapeHTML(d.name)}</h2>
              <p>${escapeHTML(d.city)}, ${escapeHTML(d.state)}, ${escapeHTML(d.country)}</p>
            </div>
          </div>
        </div>
        <div class="modal-body">
          <div class="stat-grid">
            <div class="stat-box"><div class="stat-label">Budget</div><div class="stat-value">${formatINR(d.budget_inr)}</div></div>
            <div class="stat-box"><div class="stat-label">Best season</div><div class="stat-value">${escapeHTML(d.best_season)}</div></div>
            <div class="stat-box"><div class="stat-label">Duration</div><div class="stat-value">${d.duration_days} days</div></div>
            <div class="stat-box"><div class="stat-label">Rating</div><div class="stat-value">★ ${d.rating}</div></div>
          </div>

          <p>${escapeHTML(d.description)}</p>

          <h4 style="margin-top:22px;margin-bottom:8px;font-size:1rem;">Suited for</h4>
          <div class="pill-row">
            ${d.solo_friendly ? '<span class="pill">🎒 Solo</span>' : ""}
            ${d.couple_friendly ? '<span class="pill">💞 Couple</span>' : ""}
            ${d.family_friendly ? '<span class="pill">👨‍👩‍👧 Family</span>' : ""}
            ${d.friends_friendly ? '<span class="pill">🧑‍🤝‍🧑 Friends</span>' : ""}
          </div>

          <h4 style="margin-top:18px;margin-bottom:8px;font-size:1rem;">Activities</h4>
          <div class="pill-row">${d.activities.map(a => `<span class="pill">${escapeHTML(a)}</span>`).join("")}</div>

          <h4 style="margin-top:18px;margin-bottom:8px;font-size:1rem;">Top attractions</h4>
          <div class="pill-row">${d.attractions.map(a => `<span class="pill">${escapeHTML(a)}</span>`).join("")}</div>

          <h4 style="margin-top:18px;margin-bottom:8px;font-size:1rem;">Suggested itinerary</h4>
          <div class="itinerary-list">
            ${d.itinerary.map(i => `<div class="itinerary-item"><span class="itinerary-day">Day ${i.day}</span><span>${escapeHTML(i.plan)}</span></div>`).join("")}
          </div>

          <div class="dest-card-actions" style="margin-top:24px;">
            <button class="btn btn-secondary" data-fav-toggle="${d.id}">${isFav ? "★ Saved to favorites" : "☆ Save to favorites"}</button>
            <button class="btn btn-primary" data-add-compare="${d.id}">Send to compare</button>
          </div>
        </div>
      `;
    } catch (err) {
      $("#modalPanel").innerHTML = `<div class="modal-body">${emptyHTML("Couldn't load details", err.message)}</div>`;
    }
  }

  function pushRecentlyViewed(id) {
    state.recentlyViewed = state.recentlyViewed.filter(x => x !== id);
    state.recentlyViewed.push(id);
    if (state.recentlyViewed.length > 24) state.recentlyViewed = state.recentlyViewed.slice(-24);
    saveJSON("ws_recent", state.recentlyViewed);
  }

  function bindModal() {
    document.body.addEventListener("click", (e) => {
      if (e.target.closest("[data-close-modal]") || e.target === $("#detailModal")) {
        $("#detailModal").classList.remove("active");
      }
    });
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape") $("#detailModal").classList.remove("active");
    });
  }

  /* ----------------------------- Init ----------------------------- */

  function init() {
    initTheme();
    bindNav();
    bindModal();
    bindExplore();
    bindHeroSearch();
    bindSavedTabs();
    bindCardEvents();
    refreshFavoriteButtons();
    loadHome();

    $("#aboutLink").addEventListener("click", (e) => {
      e.preventDefault();
      showToast("WanderScore scores every destination against your quiz answers — no external APIs, just a curated atlas.");
    });
  }

  document.addEventListener("DOMContentLoaded", init);
})();
