let latestResult = null;
let sortKey = "rank";
let sortDirection = "asc";

const escapeHtml = value => String(value ?? "").replace(/[&<>"']/g, char => ({
  "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
})[char]);

const BAND_ORDER = { low: 1, medium: 2, high: 3 };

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
    const bandClass = ["low", "medium", "high"].includes(band) ? band : "unknown";
    return '<tr>' +
      '<td><span class="attrition-count">#' + Number(employee.rank || 0) + '</span></td>' +
      '<td><span class="employee-name">' + escapeHtml(employee.name) + '</span><span class="employee-meta">' + escapeHtml(employee.title) + '</span><span class="employee-id">' + escapeHtml(employee.employee_id) + '</span></td>' +
      '<td>' + escapeHtml(humanize(employee.department)) + '</td>' +
      '<td><span class="risk-score">' + Number(employee.risk_score || 0).toFixed(1) + '<small>/100</small></span></td>' +
      '<td><span class="risk-band risk-band-' + bandClass + '">' + escapeHtml(band) + '</span></td>' +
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
