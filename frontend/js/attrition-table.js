let latestResult = null;
let sortKey = "rank";
let sortDirection = "asc";

const escapeHtml = value => String(value ?? "").replace(/[&<>"']/g, char => ({
  "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
})[char]);

const BAND_ORDER = { low: 1, medium: 2, high: 3 };
const BAND_STYLE = {
  low: "background:#EAF0F6;color:#244F78;border:1px solid #AFC2D4",
  medium: "background:#FFF3E5;color:#79420E;border:1px solid #E2BE91",
  high: "background:#FCECEC;color:#8B2E2E;border:1px solid #DDB0B0"
};

function humanize(value) {
  return String(value || "").replace(/_/g, " ").replace(/\b\w/g, char => char.toUpperCase());
}

function compareEmployees(a, b) {
  let left = a[sortKey];
  let right = b[sortKey];
  if (sortKey === "band") {
    left = BAND_ORDER[String(left).toLowerCase()] || 0;
    right = BAND_ORDER[String(right).toLowerCase()] || 0;
  } else if (sortKey === "rank" || sortKey === "risk_score") {
    left = Number(left || 0);
    right = Number(right || 0);
  } else {
    left = String(left || "").toLocaleLowerCase();
    right = String(right || "").toLocaleLowerCase();
  }
  const result = left < right ? -1 : left > right ? 1 : 0;
  return sortDirection === "asc" ? result : -result;
}

function factorMarkup(employee) {
  const factors = Array.isArray(employee.factors) ? employee.factors : [];
  if (!factors.length) return '<span class="factor-empty">No factor detail supplied</span>';
  return '<details class="factor-details"><summary aria-label="Show contributing factors for ' + escapeHtml(employee.name) + '">' + factors.length + ' contributing factors</summary>' +
    '<div class="factor-list">' + factors.map(factor => {
      const input = factor.input && typeof factor.input === "object" ? factor.input : {};
      const entries = Object.entries(input).map(([key, value]) =>
        '<span class="factor-input"><span>' + escapeHtml(humanize(key)) + '</span><strong>' + escapeHtml(value) + '</strong></span>'
      ).join("");
      return '<section class="factor-item"><div class="factor-item-head"><strong>' + escapeHtml(humanize(factor.factor)) + '</strong><span>' + Number(factor.weighted_points || 0).toFixed(1) + ' weighted points</span></div><div class="factor-inputs">' + entries + '</div></section>';
    }).join("") + '</div></details>';
}

function injectStyles() {
  if (document.getElementById("wfa-attrition-styles")) return;
  const style = document.createElement("style");
  style.id = "wfa-attrition-styles";
  style.textContent = [
    ".attrition-wrap{width:100%}",
    ".attrition-notice{margin:0 0 18px;padding:13px 15px;border:1px solid #DCE1E7;border-radius:10px;background:#F8FAFC;color:#596574;font-size:13px;line-height:1.6}",
    ".attrition-toolbar{display:flex;justify-content:space-between;align-items:center;gap:16px;margin-bottom:16px}",
    ".attrition-toolbar strong{font-size:15px}",
    ".attrition-toolbar span{color:#596574;font-size:13px}",
    ".attrition-scroll{max-width:100%;overflow-x:auto}",
    ".attrition-table{width:100%;min-width:920px;border-collapse:separate;border-spacing:0;font-size:14px}",
    ".attrition-table th,.attrition-table td{padding:13px 12px;border-bottom:1px solid #E7EBF0;text-align:left;vertical-align:top}",
    ".attrition-table thead th{position:sticky;top:0;background:#F8FAFC;color:#596574;font-size:12px;font-weight:800;letter-spacing:.035em}",
    ".attrition-table th[aria-sort]{white-space:nowrap}",
    ".sort-button{display:inline-flex;align-items:center;gap:6px;padding:3px 0;border:0;background:transparent;color:inherit;font:inherit;cursor:pointer}",
    ".sort-button:hover{color:#244F78}",
    ".sort-indicator{color:#244F78;font-size:15px}",
    ".employee-name{display:block;color:#202833;font-weight:800;font-size:14px}",
    ".employee-meta{display:block;margin-top:3px;color:#596574;font-size:12px}",
    ".employee-id{display:block;margin-top:4px;color:#778291;font:11px 'IBM Plex Mono',monospace}",
    ".risk-score{display:inline-flex;align-items:baseline;gap:4px;font:600 15px 'IBM Plex Mono',monospace;font-variant-numeric:tabular-nums}",
    ".risk-score small{color:#778291;font:500 11px 'IBM Plex Mono',monospace}",
    ".risk-band{display:inline-flex;align-items:center;justify-content:center;min-width:74px;padding:5px 9px;border-radius:999px;font-size:12px;font-weight:800;text-transform:capitalize}",
    ".factor-details{min-width:180px}",
    ".factor-details summary{width:max-content;max-width:100%;color:#315F88;font-size:13px;font-weight:800;cursor:pointer}",
    ".factor-list{display:grid;gap:10px;min-width:260px;margin-top:10px;padding:12px;border:1px solid #DCE1E7;border-radius:10px;background:#FAFBFC}",
    ".factor-item{display:grid;gap:7px}",
    ".factor-item-head{display:flex;justify-content:space-between;gap:12px;font-size:13px}",
    ".factor-item-head span{color:#596574;font:500 12px 'IBM Plex Mono',monospace;white-space:nowrap}",
    ".factor-inputs{display:flex;flex-wrap:wrap;gap:7px}",
    ".factor-input{display:inline-flex;gap:7px;padding:5px 8px;border-radius:6px;background:#EEF1F5;font-size:12px}",
    ".factor-input span{color:#596574}",
    ".factor-input strong{color:#202833;font-weight:800}",
    ".factor-empty{color:#596574;font-size:13px}",
    ".attrition-empty{padding:42px 20px;text-align:center;color:#596574;font-size:14px}",
    ".attrition-empty strong{display:block;margin-bottom:6px;color:#202833;font-size:16px}",
    ".attrition-count{font:500 12px 'IBM Plex Mono',monospace;color:#596574}",
    "@media(max-width:760px){.attrition-toolbar{align-items:flex-start;flex-direction:column}.attrition-table th,.attrition-table td{padding:11px 10px}}"
  ].join("");
  document.head.appendChild(style);
}

function render(result) {
  const target = document.getElementById("attrition-table");
  if (!target) return;
  if (!result || result.error) {
    target.innerHTML = result?.error
      ? '<div class="error-box" role="alert">' + escapeHtml(result.error.message) + '</div>'
      : '<div class="state-message">Attrition review is loading…</div>';
    return;
  }
  const data = result.data;
  if (!data || !Array.isArray(data.employees) || !data.employees.length) {
    target.innerHTML = '<div class="attrition-empty"><strong>No employees in the review queue</strong>The API returned no active employees for this period.</div>';
    return;
  }
  injectStyles();
  const employees = [...data.employees].sort(compareEmployees);
  const columns = [
    ["rank", "Rank"], ["name", "Employee"], ["department", "Department"],
    ["risk_score", "Risk score"], ["band", "Risk band"]
  ];
  const header = columns.map(([key, label]) => {
    const active = sortKey === key;
    const arrow = active ? (sortDirection === "asc" ? "↑" : "↓") : "↕";
    const ariaSort = active ? (sortDirection === "asc" ? "ascending" : "descending") : "none";
    return '<th scope="col" aria-sort="' + ariaSort + '"><button class="sort-button" type="button" data-sort="' + key + '" aria-label="Sort by ' + label + (active ? ", currently " + ariaSort : "") + '">' + label + '<span class="sort-indicator" aria-hidden="true">' + arrow + '</span></button></th>';
  }).join("");
  const rows = employees.map(employee => {
    const band = String(employee.band || "unknown").toLowerCase();
    const style = BAND_STYLE[band] || "background:#EEF1F5;color:#344054;border:1px solid #DCE1E7";
    return '<tr>' +
      '<td><span class="attrition-count">#' + Number(employee.rank || 0) + '</span></td>' +
      '<td><span class="employee-name">' + escapeHtml(employee.name) + '</span><span class="employee-meta">' + escapeHtml(employee.title) + '</span><span class="employee-id">' + escapeHtml(employee.employee_id) + '</span></td>' +
      '<td>' + escapeHtml(humanize(employee.department)) + '</td>' +
      '<td><span class="risk-score">' + Number(employee.risk_score || 0).toFixed(1) + '<small>/100</small></span></td>' +
      '<td><span class="risk-band" style="' + style + '">' + escapeHtml(band) + '</span></td>' +
      '<td>' + factorMarkup(employee) + '</td>' +
    '</tr>';
  }).join("");
  target.innerHTML =
    '<div class="attrition-wrap">' +
      '<div class="attrition-notice"><strong>Decision-support signal only.</strong> These heuristic scores are not predictions and must not be used alone to make employment decisions. Review the underlying factors and relevant context with care.</div>' +
      '<div class="attrition-toolbar"><strong>Top ' + employees.length + ' active employees</strong><span>Period ' + escapeHtml(data.period) + ' · Sorted by ' + escapeHtml(humanize(sortKey)) + ' (' + sortDirection + ')</span></div>' +
      '<div class="attrition-scroll"><table class="attrition-table"><caption class="sr-only">Sortable top attrition review queue with contributing factor details</caption><thead><tr>' + header + '<th scope="col">Contributing factors</th></tr></thead><tbody>' + rows + '</tbody></table></div>' +
    '</div>';
  target.querySelectorAll("[data-sort]").forEach(button => {
    button.addEventListener("click", () => {
      const next = button.dataset.sort;
      if (sortKey === next) sortDirection = sortDirection === "asc" ? "desc" : "asc";
      else { sortKey = next; sortDirection = "asc"; }
      render({ data: latestResult, error: null });
    });
  });
}

function onData(event) {
  const result = event.detail?.["/attrition/top10"];
  latestResult = result?.data || null;
  render(result);
}

document.addEventListener("wfa:data-ready", onData);
document.addEventListener("wfa:attrition-ready", event => {
  latestResult = event.detail?.data || null;
  render(event.detail);
});
document.addEventListener("wfa:tab-change", event => {
  if (event.detail?.tab === "attrition") onData({ detail: event.detail.data || {} });
});
