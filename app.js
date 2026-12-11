/* Paytm Merchant Churn Radar — Client-side Renderer */

const APP_ORDER = ["paytm", "phonepe", "bharatpe"];
const APP_COLORS = {
  paytm: "#002970",
  phonepe: "#5f259f",
  bharatpe: "#0e8a6d",
};

const state = {
  data: null,
  moneyAppFilter: "all",
  switchDirFilter: "all",
  evFilters: {
    query: "",
    app: "all",
    theme: "all",
    rating: "all",
    flag: "all",
  },
  evLimit: 40,
};

function esc(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function fmtNum(n) {
  return Number(n || 0).toLocaleString("en-IN");
}

function fmtINR(n) {
  const num = Number(n || 0);
  if (Number.isInteger(num)) {
    return "₹" + num.toLocaleString("en-IN");
  }
  return "₹" + num.toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}

function fmtDate(iso) {
  if (!iso) return "—";
  const [y, m, d] = iso.split("-");
  const months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  return `${months[Number(m) - 1] || m} ${Number(d)}, ${y}`;
}

function fmtMonth(ym) {
  const [y, m] = ym.split("-");
  const months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  return `${months[Number(m) - 1] || m} '${y.slice(2)}`;
}

function appBadge(appKey, appName) {
  return `<span class="app-badge badge-${esc(appKey)}">${esc(appName)}</span>`;
}

function starBadge(score) {
  const cls = score <= 2 ? "star-low" : score >= 4 ? "star-high" : "";
  return `<span class="star-badge ${cls}">${"★".repeat(score)}${"☆".repeat(5 - score)} (${score}★)</span>`;
}

function highlightLiterals(text, amounts) {
  let html = esc(text);
  if (!amounts || !amounts.length) return html;
  const literals = [...new Set(amounts.map((a) => a.literal))].sort((a, b) => b.length - a.length);
  for (const lit of literals) {
    const escapedLit = esc(lit);
    const re = new RegExp(escapedLit.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"), "g");
    html = html.replace(re, `<mark class="quote-highlight">${escapedLit}</mark>`);
  }
  return html;
}

function renderHeader(data) {
  const cw = data.commonWindow;
  const windowLabel = `${fmtDate(cw.start)} – ${fmtDate(cw.end)}`;
  document.getElementById("common-window-dates").textContent = windowLabel;
  document.getElementById("common-window-total").textContent =
    `${fmtNum(cw.totalReviews)} reviews across 3 apps (same window)`;
  document.getElementById("guardrail-window").textContent = windowLabel;
  document.getElementById("nav-evidence-count").textContent = fmtNum(cw.totalReviews);

  const strip = document.getElementById("sample-strip");
  strip.innerHTML = APP_ORDER.map((k) => {
    const a = data.apps[k];
    const capNote = a.reachedCap2000
      ? `Retrieved ${fmtNum(a.retrievedCount)} (2,000 cap reached)`
      : `Retrieved ${fmtNum(a.retrievedCount)} (below 2,000 cap)`;
    return `
      <div class="sample-card app-${esc(k)}">
        <div class="sample-card-head">
          <span class="sample-app-name">${esc(a.name)}</span>
          <a class="sample-pkg" href="${esc(a.storeUrl)}" target="_blank" rel="noopener">${esc(a.package)} ↗</a>
        </div>
        <div class="sample-stats">
          <span class="sample-stat">Window n = <strong>${fmtNum(a.windowCount)}</strong></span>
          <span class="sample-stat">Avg = <strong>${a.windowAvgRating.toFixed(2)}★</strong></span>
          <span class="sample-stat">1–2★ = <strong>${a.lowStarSharePct.toFixed(1)}%</strong> (${fmtNum(a.lowStarCount)})</span>
        </div>
        <div class="sample-dates">
          Common window: <code>${esc(a.windowStart)}</code> to <code>${esc(a.windowEnd)}</code><br />
          ${esc(capNote)} · Raw pull: <code>${esc(a.rawMinDate)}</code> to <code>${esc(a.rawMaxDate)}</code> · Store all-time: ${a.storeScore.toFixed(2)}★
        </div>
      </div>
    `;
  }).join("");
}

function renderThemes(data) {
  const floorBadge = document.getElementById("floor-badge");
  const suppressedCount = (data.suppressedThemes || []).length;
  floorBadge.textContent =
    suppressedCount === 0
      ? `All ${data.themes.length} themes clear ≥${data.minThemeFloor} floor`
      : `${data.themes.length} shown · ${suppressedCount} suppressed (<${data.minThemeFloor})`;

  // Table (all themes clearing floor, including Positive & General)
  const tbody = document.getElementById("themes-tbody");
  tbody.innerHTML = data.themes
    .map((t) => {
      const p = t.byApp.paytm;
      const ph = t.byApp.phonepe;
      const b = t.byApp.bharatpe;
      return `
        <tr class="clickable-row" data-theme="${esc(t.id)}" title="Click to inspect verbatim reviews for ${esc(t.label)}">
          <td><strong>${esc(t.label)}</strong></td>
          <td class="num">${fmtNum(t.totalCount)}</td>
          <td class="num col-paytm">${fmtNum(p.count)}<span class="share-sub">${p.sharePct.toFixed(1)}%</span></td>
          <td class="num col-phonepe">${fmtNum(ph.count)}<span class="share-sub">${ph.sharePct.toFixed(1)}%</span></td>
          <td class="num col-bharatpe">${fmtNum(b.count)}<span class="share-sub">${b.sharePct.toFixed(1)}%</span></td>
        </tr>
      `;
    })
    .join("");

  tbody.querySelectorAll("tr.clickable-row").forEach((tr) => {
    tr.addEventListener("click", () => {
      jumpToEvidence({ theme: tr.dataset.theme, app: "all", flag: "all" });
    });
  });

  const footnote = document.getElementById("themes-footnote");
  footnote.textContent =
    `Every theme shown clears the ≥${data.minThemeFloor}-review floor across the common-window corpus (n = ${fmtNum(data.commonWindow.totalReviews)}). Single-label primary theme per review; percentages reflect share of each app's common-window sample.`;

  // Grouped horizontal bar chart for the 7 operational complaint themes
  const opThemes = data.themes.filter((t) => t.id !== "positive" && t.id !== "general_unspecific");
  const ctx = document.getElementById("chart-themes");
  new Chart(ctx, {
    type: "bar",
    data: {
      labels: opThemes.map((t) => t.label),
      datasets: APP_ORDER.map((k) => ({
        label: data.apps[k].name,
        data: opThemes.map((t) => t.byApp[k].sharePct),
        backgroundColor: APP_COLORS[k],
        borderRadius: 4,
      })),
    },
    options: {
      indexAxis: "y",
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { position: "bottom" },
        tooltip: {
          callbacks: {
            label: (c) => {
              const t = opThemes[c.dataIndex];
              const appKey = APP_ORDER[c.datasetIndex];
              const row = t.byApp[appKey];
              return `${c.dataset.label}: ${row.sharePct.toFixed(1)}% (${row.count} reviews)`;
            },
          },
        },
      },
      scales: {
        x: {
          title: { display: true, text: "% of App Common-Window Sample (Merchant-Reported)" },
          ticks: { callback: (v) => v + "%" },
          grid: { color: "#e2e8f0" },
        },
        y: { grid: { display: false } },
      },
      onClick: (_, elements) => {
        if (!elements.length) return;
        const idx = elements[0].index;
        const appKey = APP_ORDER[elements[0].datasetIndex];
        jumpToEvidence({ theme: opThemes[idx].id, app: appKey, flag: "all" });
      },
    },
  });
}

function renderMoney(data) {
  const m = data.money;
  document.getElementById("money-kpis").innerHTML = `
    <div class="kpi-card">
      <div class="kpi-label">Merchants Naming ₹</div>
      <div class="kpi-value">${fmtNum(m.totalMerchants)}</div>
      <div class="kpi-sub">Across 3 apps in common window</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">Verbatim ₹ Mentions</div>
      <div class="kpi-value">${fmtNum(m.totalAmounts)}</div>
      <div class="kpi-sub">Held, disputed, or debited</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">Observed Range</div>
      <div class="kpi-value">${fmtINR(m.minAmount)} – ${fmtINR(m.maxAmount)}</div>
      <div class="kpi-sub">Exact min to max · No annualisation</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">Observed Median</div>
      <div class="kpi-value">${fmtINR(m.medianAmount)}</div>
      <div class="kpi-sub">Paytm median: ${fmtINR(m.byApp.paytm.medianAmount)}</div>
    </div>
  `;

  // Per-app summary table
  document.getElementById("money-summary-tbody").innerHTML = APP_ORDER.map((k) => {
    const a = data.apps[k];
    const ma = m.byApp[k];
    return `
      <tr>
        <td>${appBadge(k, a.name)}</td>
        <td class="num">${fmtNum(ma.merchantCount)}</td>
        <td class="num">${fmtNum(ma.mentionCount)}</td>
        <td class="num">${ma.mentionCount ? fmtINR(ma.minAmount) : "—"}</td>
        <td class="num">${ma.mentionCount ? fmtINR(ma.medianAmount) : "—"}</td>
        <td class="num">${ma.mentionCount ? fmtINR(ma.maxAmount) : "—"}</td>
      </tr>
    `;
  }).join("");

  // Distribution bar chart
  const ctx = document.getElementById("chart-money");
  new Chart(ctx, {
    type: "bar",
    data: {
      labels: m.buckets.map((b) => b.label),
      datasets: APP_ORDER.map((k) => ({
        label: data.apps[k].name,
        data: m.buckets.map((b) => b[k]),
        backgroundColor: APP_COLORS[k],
        borderRadius: 4,
      })),
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { position: "bottom" },
      },
      scales: {
        x: { stacked: true, grid: { display: false } },
        y: {
          stacked: true,
          beginAtZero: true,
          ticks: { stepSize: 2 },
          title: { display: true, text: "Verbatim Mentions" },
          grid: { color: "#e2e8f0" },
        },
      },
    },
  });

  // Ledger filter buttons
  document.querySelectorAll("#money-app-filters .pill-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll("#money-app-filters .pill-btn").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      state.moneyAppFilter = btn.dataset.app;
      renderMoneyLedger();
    });
  });

  renderMoneyLedger();
}

function renderMoneyLedger() {
  const recs = state.data.money.records.filter(
    (r) => state.moneyAppFilter === "all" || r.app === state.moneyAppFilter
  );
  const tbody = document.getElementById("money-ledger-tbody");
  if (!recs.length) {
    tbody.innerHTML = `<tr><td colspan="5">No merchant-reported rupee amounts in this slice.</td></tr>`;
    return;
  }
  tbody.innerHTML = recs
    .map((r) => {
      const chips = r.amounts
        .map(
          (a) =>
            `<span class="amt-chip amt-${esc(a.kind)}">${fmtINR(a.amount)} <span class="amt-kind">${esc(a.kind)}</span></span>`
        )
        .join("");
      return `
        <tr>
          <td class="num">${esc(r.date)}</td>
          <td>${appBadge(r.app, r.appName)}</td>
          <td>${starBadge(r.score)}</td>
          <td class="num">${chips}</td>
          <td><div class="quote-text">${highlightLiterals(r.content, r.amounts)}</div></td>
        </tr>
      `;
    })
    .join("");
}

function renderSwitching(data) {
  const sw = data.switching;
  const tbody = document.getElementById("switching-matrix-tbody");
  tbody.innerHTML = sw.table
    .map((row) => {
      let dirHtml = `<span class="dir-badge dir-peer">Peer → Peer</span>`;
      if (row.fromApp === "Paytm") {
        dirHtml = `<span class="dir-badge dir-outbound">Outbound from Paytm</span>`;
      } else if (row.toApp === "Paytm") {
        dirHtml = `<span class="dir-badge dir-inbound">Inbound to Paytm</span>`;
      }
      return `
        <tr>
          <td><strong>${esc(row.fromApp)}</strong></td>
          <td>→ <strong>${esc(row.toApp)}</strong></td>
          <td>${dirHtml}</td>
          <td class="num"><strong>${fmtNum(row.count)}</strong></td>
        </tr>
      `;
    })
    .join("");

  document.querySelectorAll("#switch-dir-filters .pill-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll("#switch-dir-filters .pill-btn").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      state.switchDirFilter = btn.dataset.dir;
      renderSwitchingQuotes();
    });
  });

  renderSwitchingQuotes();
}

function renderSwitchingQuotes() {
  const recs = state.data.switching.records.filter((r) => {
    if (state.switchDirFilter === "all") return true;
    if (state.switchDirFilter === "from-paytm") return r.app === "paytm";
    if (state.switchDirFilter === "to-paytm") return r.app !== "paytm" && r.switchTargets.includes("Paytm");
    return r.app !== "paytm" && !r.switchTargets.includes("Paytm");
  });

  const wrap = document.getElementById("switching-quotes");
  if (!recs.length) {
    wrap.innerHTML = `<p class="card-sub">No verbatim switching quotes match this filter.</p>`;
    return;
  }

  wrap.innerHTML = recs
    .map((r) => {
      const targets = r.switchTargets.map((t) => `→ <strong>${esc(t)}</strong>`).join(", ");
      return `
        <article class="quote-card">
          <div class="quote-meta">
            ${appBadge(r.app, r.appName)}
            <span>${targets}</span>
            <span class="quote-date">${esc(r.date)}</span>
            ${starBadge(r.score)}
          </div>
          <p class="quote-text">“${esc(r.content)}”</p>
        </article>
      `;
    })
    .join("");
}

function renderTrends(data) {
  const m = data.monthly;
  const total12m = APP_ORDER.reduce((acc, k) => acc + (m.byApp[k].totalIn12m || 0), 0);
  document.getElementById("trend-total-reviews").textContent = fmtNum(total12m);

  const labels = m.months.map((ym) =>
    ym === m.partialCurrentMonth ? `${fmtMonth(ym)}*` : fmtMonth(ym)
  );

  // Average rating line chart
  new Chart(document.getElementById("chart-monthly-rating"), {
    type: "line",
    data: {
      labels,
      datasets: APP_ORDER.map((k) => ({
        label: data.apps[k].name,
        data: m.byApp[k].points.map((pt) => pt.avgRating),
        borderColor: APP_COLORS[k],
        backgroundColor: APP_COLORS[k],
        borderWidth: 2.5,
        pointRadius: 3.5,
        tension: 0.25,
      })),
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { position: "bottom" },
        tooltip: {
          callbacks: {
            label: (c) => {
              const appKey = APP_ORDER[c.datasetIndex];
              const pt = m.byApp[appKey].points[c.dataIndex];
              return `${c.dataset.label}: ${pt.avgRating.toFixed(2)}★ (n=${fmtNum(pt.count)}, 1–2★=${pt.lowSharePct}%)`;
            },
          },
        },
      },
      scales: {
        y: {
          min: 1,
          max: 5,
          ticks: { stepSize: 0.5, callback: (v) => v.toFixed(1) + "★" },
          grid: { color: "#e2e8f0" },
        },
        x: { grid: { display: false } },
      },
    },
  });

  // Monthly volume grouped bar chart
  new Chart(document.getElementById("chart-monthly-volume"), {
    type: "bar",
    data: {
      labels,
      datasets: APP_ORDER.map((k) => ({
        label: data.apps[k].name,
        data: m.byApp[k].points.map((pt) => pt.count),
        backgroundColor: APP_COLORS[k],
        borderRadius: 3,
      })),
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { position: "bottom" },
      },
      scales: {
        y: {
          beginAtZero: true,
          title: { display: true, text: "Public Reviews / Month" },
          grid: { color: "#e2e8f0" },
        },
        x: { grid: { display: false } },
      },
    },
  });
}

function setupEvidence(data) {
  const themeSelect = document.getElementById("ev-theme");
  themeSelect.innerHTML =
    `<option value="all">All themes</option>` +
    data.themes.map((t) => `<option value="${esc(t.id)}">${esc(t.label)} (${fmtNum(t.totalCount)})</option>`).join("");

  const bind = (id, key) => {
    const el = document.getElementById(id);
    const evt = el.tagName === "INPUT" ? "input" : "change";
    el.addEventListener(evt, () => {
      state.evFilters[key] = el.value;
      state.evLimit = 40;
      renderEvidenceList();
    });
  };

  bind("ev-search", "query");
  bind("ev-app", "app");
  bind("ev-theme", "theme");
  bind("ev-rating", "rating");
  bind("ev-flag", "flag");

  document.getElementById("btn-load-more").addEventListener("click", () => {
    state.evLimit += 40;
    renderEvidenceList();
  });

  document.getElementById("btn-reset-evidence").addEventListener("click", () => {
    state.evFilters = { query: "", app: "all", theme: "all", rating: "all", flag: "all" };
    state.evLimit = 40;
    document.getElementById("ev-search").value = "";
    document.getElementById("ev-app").value = "all";
    document.getElementById("ev-theme").value = "all";
    document.getElementById("ev-rating").value = "all";
    document.getElementById("ev-flag").value = "all";
    renderEvidenceList();
  });

  renderEvidenceList();
}

function jumpToEvidence(overrides) {
  state.evFilters = { ...state.evFilters, ...overrides };
  state.evLimit = 40;
  document.getElementById("ev-app").value = state.evFilters.app;
  document.getElementById("ev-theme").value = state.evFilters.theme;
  document.getElementById("ev-flag").value = state.evFilters.flag;
  renderEvidenceList();
  document.getElementById("evidence").scrollIntoView({ behavior: "smooth" });
}

function renderEvidenceList() {
  const f = state.evFilters;
  const q = f.query.trim().toLowerCase();
  const themeMap = Object.fromEntries(state.data.themes.map((t) => [t.id, t.label]));

  const filtered = state.data.reviews.filter((r) => {
    if (f.app !== "all" && r.app !== f.app) return false;
    if (f.theme !== "all" && r.theme !== f.theme) return false;
    if (f.rating === "low" && r.score > 2) return false;
    if (f.rating !== "all" && f.rating !== "low" && r.score !== Number(f.rating)) return false;
    if (f.flag === "money" && (!r.amounts || !r.amounts.length)) return false;
    if (f.flag === "switching" && (!r.switchTargets || !r.switchTargets.length)) return false;
    if (q && !r.content.toLowerCase().includes(q)) return false;
    return true;
  });

  const isFiltered =
    q !== "" || f.app !== "all" || f.theme !== "all" || f.rating !== "all" || f.flag !== "all";
  document.getElementById("btn-reset-evidence").classList.toggle("hidden", !isFiltered);

  const visible = filtered.slice(0, state.evLimit);
  document.getElementById("ev-showing-count").textContent =
    `Showing ${fmtNum(visible.length)} of ${fmtNum(filtered.length)} matching reviews (common window n = ${fmtNum(state.data.commonWindow.totalReviews)})`;

  const list = document.getElementById("evidence-list");
  if (!visible.length) {
    list.innerHTML = `<p class="card-sub">No reviews match the current filter combination.</p>`;
  } else {
    list.innerHTML = visible
      .map((r) => {
        const amtChips = (r.amounts || [])
          .map(
            (a) =>
              `<span class="amt-chip amt-${esc(a.kind)}">${fmtINR(a.amount)} <span class="amt-kind">${esc(a.kind)}</span></span>`
          )
          .join("");
        const swChip =
          r.switchTargets && r.switchTargets.length
            ? `<span class="dir-badge ${r.app === "paytm" ? "dir-outbound" : r.switchTargets.includes("Paytm") ? "dir-inbound" : "dir-peer"}">→ ${esc(r.switchTargets.join(", "))}</span>`
            : "";
        return `
          <article class="ev-card">
            <div class="ev-header">
              <div class="ev-left">
                ${appBadge(r.app, r.appName)}
                ${starBadge(r.score)}
                <span class="theme-pill">${esc(themeMap[r.theme] || r.theme)}</span>
                ${swChip}
                ${amtChips}
              </div>
              <span class="quote-date">${esc(r.date)}</span>
            </div>
            <p class="quote-text">${highlightLiterals(r.content, r.amounts)}</p>
          </article>
        `;
      })
      .join("");
  }

  const loadMoreWrap = document.getElementById("ev-load-more-wrap");
  loadMoreWrap.classList.toggle("hidden", visible.length >= filtered.length);
}

function setupNavHighlight() {
  const pills = document.querySelectorAll(".nav-pill");
  const sections = [...pills]
    .map((p) => document.querySelector(p.getAttribute("href")))
    .filter(Boolean);

  const obs = new IntersectionObserver(
    (entries) => {
      for (const e of entries) {
        if (e.isIntersecting) {
          pills.forEach((p) => p.classList.toggle("active", p.getAttribute("href") === `#${e.target.id}`));
        }
      }
    },
    { rootMargin: "-25% 0px -65% 0px" }
  );
  sections.forEach((s) => obs.observe(s));
}

async function init() {
  const loading = document.getElementById("loading-banner");
  const errEl = document.getElementById("error-banner");
  try {
    const res = await fetch("./data/dashboard_data.json");
    if (!res.ok) throw new Error(`HTTP ${res.status} loading data/dashboard_data.json`);
    const data = await res.json();
    state.data = data;

    loading.classList.add("hidden");
    renderHeader(data);
    renderThemes(data);
    renderMoney(data);
    renderSwitching(data);
    renderTrends(data);
    setupEvidence(data);
    setupNavHighlight();
  } catch (err) {
    loading.classList.add("hidden");
    errEl.textContent = `Failed to load dashboard data: ${err.message}`;
    errEl.classList.remove("hidden");
  }
}

document.addEventListener("DOMContentLoaded", init);
