let intervalId = null;
let inFlight = false;
let active = false;
let latestData = null;
let refreshError = null;

const escapeHtml = value => String(value ?? "").replace(/[&<>"']/g, char => ({
  "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
})[char]);

function injectStyles() {
  if (document.getElementById("wfa-health-styles")) return;
  const style = document.createElement("style");
  style.id = "wfa-health-styles";
  style.textContent = [
    ".health-widget{display:grid;gap:16px}",
    ".health-metrics{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px}",
    ".health-metric{min-width:0;padding:15px 16px;border:1px solid #DCE1E7;border-radius:11px;background:#fff}",
    ".health-metric-head{display:flex;justify-content:space-between;align-items:center;gap:8px;color:#596574;font-size:13px;font-weight:700}",
    ".health-metric-total{display:block;margin-top:10px;color:#202833;font:600 25px/1.15 'IBM Plex Mono',monospace;font-variant-numeric:tabular-nums}",
    ".health-sparkline{display:block;width:100%;height:42px;margin-top:6px;overflow:visible}",
    ".health-footer{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:12px;padding:15px 16px;border:1px solid #DCE1E7;border-radius:11px;background:#F8FAFC}",
    ".health-status{display:inline-flex;align-items:center;gap:8px;padding:6px 10px;border-radius:999px;font-size:12px;font-weight:800;text-transform:uppercase;letter-spacing:.04em}",
    ".health-status:before{content:'';width:7px;height:7px;border-radius:50%;background:currentColor}",
    ".health-status-ok{background:#EAF0F6;color:#244F78;border:1px solid #AFC2D4}",
    ".health-status-stale{background:#FFF3E5;color:#79420E;border:1px solid #E2BE91}",
    ".health-status-unknown{background:#EEF1F5;color:#596574;border:1px solid #DCE1E7}",
    ".health-aggregator-copy{display:grid;gap:4px}",
    ".health-aggregator-copy strong{font-size:14px}",
    ".health-aggregator-copy span,.health-refresh-meta{color:#596574;font-size:12px}",
    ".health-refresh-error{padding:10px 13px;border:1px solid #E2BE91;border-radius:8px;background:#FFF8EF;color:#79420E;font-size:13px}",
    "@media(max-width:760px){.health-metrics{grid-template-columns:1fr}.health-metric{display:grid;grid-template-columns:1fr 110px;align-items:center}.health-metric-head{grid-column:1/-1}.health-metric-total{margin-top:6px}.health-sparkline{grid-column:2;grid-row:2;height:40px;margin:4px 0 0}}"
  ].join("");
  document.head.appendChild(style);
}

function formatTime(value) {
  if (!value) return "No successful run recorded";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "Last success time unavailable";
  return date.toLocaleString([], { day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit" });
}

function totalFor(series) {
  if (Number.isFinite(Number(series?.total))) return Number(series.total);
  return (series?.points || []).reduce((sum, point) => sum + Number(point.value || 0), 0);
}

function sparkline(series, label, color) {
  const points = Array.isArray(series?.points) ? series.points : [];
  if (points.length < 2) {
    return '<svg class="health-sparkline" viewBox="0 0 160 42" role="img" aria-label="' + escapeHtml(label) + ': not enough data for a trend line"><line x1="4" y1="21" x2="156" y2="21" stroke="#CBD4DE" stroke-width="2" stroke-dasharray="4 4"></line></svg>';
  }
  const values = points.map(point => Number(point.value || 0));
  const min = Math.min(0, ...values);
  const max = Math.max(1, ...values);
  const range = max - min || 1;
  const coords = values.map((value, index) => {
    const x = 4 + (index / (values.length - 1)) * 152;
    const y = 36 - ((value - min) / range) * 30;
    return x.toFixed(1) + "," + y.toFixed(1);
  }).join(" ");
  return '<svg class="health-sparkline" viewBox="0 0 160 42" role="img" aria-label="' + escapeHtml(label) + ' trend over the last 60 minutes"><polyline points="' + coords + '" fill="none" stroke="' + color + '" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"></polyline></svg>';
}

function render(result) {
  const target = document.getElementById("health-widget");
  if (!target) return;
  if (!result || result.error) {
    if (latestData) {
      render({ data: latestData, error: null });
      return;
    }
    target.innerHTML = '<div class="error-box" role="alert">' + escapeHtml(result?.error?.message || "System health is unavailable.") + '</div>';
    return;
  }
  const data = result.data;
  if (!data) {
    target.innerHTML = '<div class="state-message">System health is loading…</div>';
    return;
  }
  latestData = data;
  injectStyles();
  const aggregator = data.aggregator || { status: "unknown" };
  const status = ["ok", "stale", "unknown"].includes(aggregator.status) ? aggregator.status : "unknown";
  const generated = data.generated_at ? formatTime(data.generated_at) : "Update time unavailable";
  const cards = [
    { key: "api_requests", label: "API requests", color: "#315F88" },
    { key: "api_5xx", label: "API 5xx errors", color: "#B56A20" },
    { key: "lambda_errors", label: "Lambda errors", color: "#A33A3A" }
  ];
  target.innerHTML =
    '<div class="health-widget" aria-live="polite">' +
      '<div class="health-metrics">' + cards.map(card => {
        const series = data[card.key] || { total: 0, points: [] };
        return '<article class="health-metric"><div class="health-metric-head"><span>' + card.label + '</span><span class="health-refresh-meta">60 min</span></div><strong class="health-metric-total">' + totalFor(series).toLocaleString() + '</strong>' + sparkline(series, card.label, card.color) + '</article>';
      }).join("") + '</div>' +
      '<div class="health-footer"><div class="health-aggregator-copy"><strong>Analytics aggregator</strong><span>Last successful run · ' + escapeHtml(formatTime(aggregator.last_success_at)) + '</span></div><span class="health-status health-status-' + status + '">' + status + '</span><span class="health-refresh-meta">Updated ' + escapeHtml(generated) + ' · Refreshes every 60 seconds</span></div>' +
      (refreshError ? '<div class="health-refresh-error" role="status">Latest refresh failed. Showing the last successful health snapshot.</div>' : '') +
    '</div>';
}

async function refreshNow() {
  if (!active || inFlight || document.visibilityState === "hidden" || !window.WFA?.api) return;
  inFlight = true;
  try {
    const data = await window.WFA.api.get("/system/health");
    refreshError = null;
    render({ data, error: null });
  } catch (error) {
    refreshError = error;
    if (latestData) render({ data: latestData, error: null });
    else render({ error });
  } finally {
    inFlight = false;
  }
}

function startAutoRefresh() {
  if (intervalId !== null) return;
  active = true;
  intervalId = window.setInterval(refreshNow, 60000);
}

function stopAutoRefresh() {
  active = false;
  if (intervalId !== null) window.clearInterval(intervalId);
  intervalId = null;
}

function onData(event) {
  const result = event.detail?.["/system/health"];
  if (result) {
    refreshError = result.error || null;
    render(result);
  }
}

document.addEventListener("wfa:data-ready", onData);
document.addEventListener("wfa:tab-change", event => {
  if (event.detail?.tab === "overview") {
    onData({ detail: event.detail.data || {} });
    startAutoRefresh();
  } else {
    stopAutoRefresh();
  }
});
document.addEventListener("visibilitychange", () => {
  if (active && document.visibilityState === "visible") refreshNow();
});
