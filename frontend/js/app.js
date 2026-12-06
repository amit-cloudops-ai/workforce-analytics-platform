import { loadConfig, isLiveConfigReady } from "./config.js";
import { CognitoAuth } from "./auth.js";
import { ApiClient } from "./api.js";
import { icon } from "./icons.js";

const app = document.getElementById("app");
const NAV = [
  { id: "overview", label: "Overview", title: "Workforce overview", description: "A clear view of workforce movement, utilisation and hiring." },
  { id: "attrition", label: "Attrition review", title: "Attrition risk review", description: "A transparent review queue with contributing factors. Scores are heuristic signals, not predictions." },
  { id: "org", label: "Organisation", title: "Organisation structure", description: "Explore reporting lines, teams and manager relationships." }
];

let config;
let auth;
let api;
let currentData = {};
let activeTab = "overview";
let isRefreshing = false;

function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, char => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
  })[char]);
}

function initials(name) {
  return String(name || "W").split(/\s+/).slice(0, 2).map(part => part[0]).join("").toUpperCase();
}

function renderLogin(message = "") {
  app.innerHTML =
    '<main class="auth-screen">' +
      '<section class="auth-story">' +
        '<a class="brand" href="./" aria-label="Workforce Intelligence home"><span class="brand-mark">W</span><span class="brand-copy"><strong>Workforce intelligence</strong><span>People. Patterns. Perspective.</span></span></a>' +
        '<div><div class="eyebrow">Workforce analytics platform</div><h1>See the shape of your workforce.</h1><p>A composed, evidence-led view of headcount, hiring, leave utilisation and organisational health—built for HR and leadership teams.</p></div>' +
        '<div class="auth-statline"><span><strong>06</strong> live data views</span><span><strong>01</strong> trusted source of truth</span><span><strong>AA</strong> accessible by design</span></div>' +
      '</section>' +
      '<section class="auth-card-wrap"><div class="auth-card"><div class="eyebrow">Secure workspace</div><h2>Sign in to continue</h2><p>Use your organisation account to access workforce insights.</p>' +
        (message ? '<div class="error-box" role="alert">' + escapeHtml(message) + '</div>' : '') +
        (config.configMissing ? '<div class="notice">The dashboard is ready, but the deployment configuration is not available yet. Sign-in becomes available when Cognito and the API endpoint are configured.</div>' : '') +
        '<button class="button button-primary" id="login-button" ' + (!isLiveConfigReady(config) ? "disabled" : "") + '>Continue with organisation sign-in</button>' +
        '<div class="auth-footnote">Access is restricted to authorised HR Admin and Leadership groups. Your session is held in this browser tab and is never stored as a long-lived local credential.</div>' +
      '</div></section>' +
    '</main>';
  const button = document.getElementById("login-button");
  if (button) button.addEventListener("click", () => auth.beginLogin().catch(error => renderLogin(error.message)));
}

function renderDenied() {
  app.innerHTML =
    '<main class="access-denied"><span class="brand-mark" style="margin:auto">W</span><h1>Access not available</h1><p>Your account is signed in, but it is not assigned to the HR Admin or Leadership access groups. Contact your workspace administrator if you believe this is incorrect.</p><button class="button button-primary" id="denied-logout">Sign out</button></main>';
  document.getElementById("denied-logout").addEventListener("click", () => auth.logout());
}

function navMarkup(mobile = false) {
  return NAV.map(item =>
    '<button class="nav-item" data-tab="' + item.id + '" aria-current="' + (activeTab === item.id ? "page" : "false") + '">' +
      icon(item.id === "overview" ? "overview" : item.id === "attrition" ? "attrition" : "org") +
      '<span>' + item.label + '</span></button>'
  ).join("");
}

function shellMarkup(user) {
  const displayName = config.mock ? "Demo workspace" : user.name;
  const role = config.mock ? "Sample data" : (user.groups.includes("HR_Admin") ? "HR Admin" : "Leadership");
  return '<div class="app-layout">' +
    '<aside class="sidebar" id="sidebar" aria-label="Primary navigation">' +
      '<a class="brand" href="#overview"><span class="brand-mark">W</span><span class="brand-copy"><strong>Workforce intelligence</strong><span>People. Patterns. Perspective.</span></span></a>' +
      '<div class="nav-label">Workspace</div><nav class="primary-nav">' + navMarkup() + '</nav>' +
      '<div class="sidebar-bottom"><div class="sidebar-note"><strong>Decision support, not prediction</strong><p>Risk scores are transparent review signals. They must never be used alone for employment decisions.</p></div>' +
      '<div class="sidebar-footer"><span>V1 · Executive Signal</span><a href="https://useanimations.com" target="_blank" rel="noopener noreferrer">Icons by useAnimations</a></div></div>' +
    '</aside>' +
    '<div class="main-column"><header class="topbar"><div class="topbar-left"><button class="icon-button mobile-menu" id="menu-button" aria-label="Open navigation" aria-expanded="false">' + icon("menu") + '</button><div><div class="eyebrow">Workforce intelligence</div><div class="topbar-title" id="topbar-title">Workforce overview</div></div></div>' +
      '<div class="topbar-actions"><span class="freshness"><i class="freshness-dot"></i><span id="freshness-label">Loading data freshness</span></span><div class="user-chip"><span class="avatar" aria-hidden="true">' + escapeHtml(initials(displayName)) + '</span><span class="user-meta"><strong>' + escapeHtml(displayName) + '</strong><span>' + escapeHtml(role) + '</span></span></div>' +
      '<button class="icon-button" id="refresh-button" aria-label="Refresh dashboard data" title="Refresh data">' + icon("refresh") + '</button>' +
      (config.mock ? '<a class="button" href="./">Exit demo</a>' : '<button class="icon-button" id="logout-button" aria-label="Sign out" title="Sign out">' + icon("logout") + '</button>') +
      '</div></header><main id="main-content" class="page-wrap" tabindex="-1"><div id="view-root"></div><footer class="app-footer"><span>Workforce Intelligence · Executive Signal</span><span>Internal workforce information · Handle with care</span></footer></main></div>' +
    '<nav class="mobile-nav" aria-label="Mobile navigation">' + navMarkup(true) + '</nav></div>';
}

function viewMarkup() {
  const item = NAV.find(entry => entry.id === activeTab) || NAV[0];
  document.getElementById("topbar-title").textContent = item.title;
  if (activeTab === "overview") {
    return '<section class="page-heading"><div><div class="eyebrow">People & performance</div><h1>' + item.title + '</h1><p>' + item.description + '</p></div><div class="page-actions"><label class="eyebrow" for="period-select">Reporting period</label><select class="period-select" id="period-select" aria-label="Reporting period"><option value="12">Last 12 months</option><option value="6">Last 6 months</option><option value="3">Last 3 months</option></select></div></section>' +
      '<div class="content-stack"><section class="kpi-grid" aria-label="Workforce summary"><article class="kpi-card"><div class="kpi-top"><span>Current headcount</span><span class="kpi-icon">' + icon("overview") + '</span></div><strong class="kpi-value" id="kpi-headcount">—</strong><div class="kpi-foot">Across all departments</div></article><article class="kpi-card"><div class="kpi-top"><span>Hires this period</span><span class="kpi-icon">' + icon("attrition") + '</span></div><strong class="kpi-value" id="kpi-hires">—</strong><div class="kpi-foot">New workforce additions</div></article><article class="kpi-card"><div class="kpi-top"><span>Departures this period</span><span class="kpi-icon">' + icon("logout") + '</span></div><strong class="kpi-value" id="kpi-departures">—</strong><div class="kpi-foot">Recorded workforce exits</div></article><article class="kpi-card"><div class="kpi-top"><span>High-risk review</span><span class="kpi-icon">' + icon("server") + '</span></div><strong class="kpi-value" id="kpi-high-risk">—</strong><div class="kpi-foot">Employees in high band · review only</div></article></section>' +
      '<section class="analytics-grid"><article class="panel"><div class="panel-header"><div><h2 class="panel-title">Headcount movement</h2><p class="panel-subtitle">Monthly hires and departures by department</p></div><span class="panel-meta">12 MONTHS</span></div><div id="headcount-chart" class="chart-frame"><div class="state-message">Preparing headcount visualisation…</div></div></article><article class="panel"><div class="panel-header"><div><h2 class="panel-title">Leave utilisation</h2><p class="panel-subtitle">Current month compared with the three-month average</p></div><span class="panel-meta" id="leave-period">—</span></div><div id="leave-chart" class="chart-frame"><div class="state-message">Preparing leave visualisation…</div></div></article></section>' +
      '<section class="analytics-grid equal"><article class="panel"><div class="panel-header"><div><h2 class="panel-title">Recruitment funnel</h2><p class="panel-subtitle">Candidate progression by stage</p></div><span class="panel-meta" id="funnel-period">—</span></div><div id="funnel-chart" class="chart-frame"><div class="state-message">Preparing recruitment visualisation…</div></div></article><article class="panel"><div class="panel-header"><div><h2 class="panel-title">Attrition risk distribution</h2><p class="panel-subtitle">Portfolio distribution across risk bands</p></div><span class="panel-meta" id="risk-period">—</span></div><div id="risk-chart" class="chart-frame"><div class="state-message">Preparing risk visualisation…</div></div></article></section>' +
      '<section class="panel"><div class="panel-header"><div><h2 class="panel-title">Review and organisation</h2><p class="panel-subtitle">Move from workforce-level signals to transparent detail.</p></div></div><div class="analytics-grid equal"><button class="button" data-tab="attrition">Open attrition review →</button><button class="button" data-tab="org">Explore organisation →</button></div></section>' +
      '<section class="panel"><div class="panel-header"><div><h2 class="panel-title">System health</h2><p class="panel-subtitle">Service activity over the last 60 minutes</p></div><span class="panel-meta">LIVE STATUS</span></div><div id="health-widget"><div class="state-message">Loading system health…</div></div></section></div>';
  }
  if (activeTab === "attrition") {
    return '<section class="page-heading"><div><div class="eyebrow">People insights · Review queue</div><h1>' + item.title + '</h1><p>' + item.description + '</p></div></section><section class="panel"><div id="attrition-table"><div class="state-message">Loading attrition review…</div></div></section>';
  }
  return '<section class="page-heading"><div><div class="eyebrow">People insights · Reporting lines</div><h1>' + item.title + '</h1><p>' + item.description + '</p></div></section><section class="panel"><div id="org-chart"><div class="state-message">Loading organisation structure…</div></div></section>';
}

function setFreshness(data) {
  const times = Object.values(data).map(item => item.data && item.data.generated_at).filter(Boolean).sort();
  const label = document.getElementById("freshness-label");
  if (label) label.textContent = times.length ? "Updated " + new Date(times[times.length - 1]).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }) : "Freshness unavailable";
}

function setKpis(data) {
  const head = data["/metrics/headcount"]?.data;
  const attrition = data["/attrition/top10"]?.data;
  const set = (id, value) => { const el = document.getElementById(id); if (el) el.textContent = value ?? "—"; };
  if (head) {
    const last = head.totals.headcount.length - 1;
    set("kpi-headcount", head.totals.headcount[last]);
    set("kpi-hires", head.totals.hires.reduce((sum, value) => sum + value, 0));
    set("kpi-departures", head.totals.departures.reduce((sum, value) => sum + value, 0));
  }
  if (attrition) set("kpi-high-risk", attrition.distribution.high);
}

function showOverviewErrors(data) {
  Object.entries(data).forEach(([path, result]) => {
    if (!result.error) return;
    const target = path === "/metrics/headcount" ? "headcount-chart" :
      path === "/metrics/leave" ? "leave-chart" :
      path === "/metrics/funnel" ? "funnel-chart" :
      path === "/attrition/top10" ? "risk-chart" :
      path === "/system/health" ? "health-widget" : null;
    const node = target && document.getElementById(target);
    if (node) node.innerHTML = '<div class="error-box" role="alert">' + escapeHtml(result.error.message) + '</div>';
  });
}

function announceData(data) {
  currentData = data;
  setFreshness(data);
  setKpis(data);
  showOverviewErrors(data);
  document.dispatchEvent(new CustomEvent("wfa:data-ready", { detail: data }));
}

async function refreshData() {
  if (isRefreshing) return;
  isRefreshing = true;
  const button = document.getElementById("refresh-button");
  if (button) button.disabled = true;
  try {
    const data = await api.dashboard();
    announceData(data);
  } catch (error) {
    const root = document.getElementById("view-root");
    if (root) root.insertAdjacentHTML("afterbegin", '<div class="error-box" role="alert">' + escapeHtml(error.message) + '</div>');
  } finally {
    isRefreshing = false;
    if (button) button.disabled = false;
  }
}

function switchTab(tab) {
  if (!NAV.some(item => item.id === tab)) return;
  activeTab = tab;
  const root = document.getElementById("view-root");
  root.innerHTML = viewMarkup();
  document.querySelectorAll("[data-tab]").forEach(button => {
    button.setAttribute("aria-current", button.dataset.tab === activeTab ? "page" : "false");
  });
  document.dispatchEvent(new CustomEvent("wfa:tab-change", { detail: { tab, data: currentData } }));
  if (activeTab === "overview") announceData(currentData);
  if (activeTab === "attrition") document.dispatchEvent(new CustomEvent("wfa:attrition-ready", { detail: currentData["/attrition/top10"] }));
  if (activeTab === "org") document.dispatchEvent(new CustomEvent("wfa:org-ready", { detail: currentData["/org/tree"] }));
  window.location.hash = activeTab;
  document.getElementById("sidebar")?.classList.remove("is-open");
}

function mountApp(user) {
  app.innerHTML = shellMarkup(user);
  document.getElementById("view-root").innerHTML = viewMarkup();
  document.querySelectorAll("[data-tab]").forEach(button => button.addEventListener("click", () => switchTab(button.dataset.tab)));
  document.getElementById("refresh-button").addEventListener("click", refreshData);
  document.getElementById("logout-button")?.addEventListener("click", () => auth.logout());
  const menu = document.getElementById("menu-button");
  menu?.addEventListener("click", () => {
    const sidebar = document.getElementById("sidebar");
    const open = sidebar.classList.toggle("is-open");
    menu.setAttribute("aria-expanded", String(open));
    menu.setAttribute("aria-label", open ? "Close navigation" : "Open navigation");
  });
  const period = document.getElementById("period-select");
  period?.addEventListener("change", async () => {
    try {
      const result = await api.get("/metrics/headcount", { months: period.value });
      currentData["/metrics/headcount"] = { data: result, error: null };
      announceData(currentData);
    } catch (error) {
      document.getElementById("headcount-chart").innerHTML = '<div class="error-box">' + escapeHtml(error.message) + '</div>';
    }
  });
  const initialTab = NAV.some(item => item.id === window.location.hash.slice(1)) ? window.location.hash.slice(1) : "overview";
  switchTab(initialTab);
  refreshData();
}

async function loadFeatureModules() {
  const modules = [
    "./charts/headcount.js",
    "./charts/leave.js",
    "./charts/funnel.js",
    "./charts/risk.js",
    "./attrition-table.js",
    "./org-chart.js",
    "./health-widget.js"
  ];
  await Promise.all(modules.map(path => import(path).catch(() => null)));
}

async function boot() {
  try {
    await loadFeatureModules();
    config = await loadConfig();
    auth = new CognitoAuth(config);
    api = new ApiClient(config, auth);
    window.WFA = Object.freeze({ api, config });
    if (config.mock) {
      mountApp({ name: "Demo workspace", groups: ["HR_Admin"] });
      return;
    }
    if (config.configMissing) {
      renderLogin();
      return;
    }
    if (new URLSearchParams(window.location.search).has("error")) {
      renderLogin("Sign-in was not completed. Please try again.");
      return;
    }
    try { await auth.handleCallback(); } catch (error) { renderLogin(error.message); return; }
    if (!auth.idToken) { renderLogin(); return; }
    if (!auth.isAuthorised()) { renderDenied(); return; }
    mountApp(auth.currentUser());
  } catch (error) {
    app.innerHTML = '<main class="page-wrap"><div class="error-box" role="alert">The dashboard could not start: ' + escapeHtml(error.message) + '</div></main>';
  }
}

boot();
