const BLUE = "#0057B8";
const ORANGE = "#B45100";
let chart = null;
let selectedDepartment = "all";
let latestData = null;

const escapeHtml = value => String(value ?? "").replace(/[&<>"']/g, char => ({
  "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
})[char]);

function seriesFor(data) {
  if (selectedDepartment === "all") {
    return {
      hires: data.months.map((_, index) => data.departments.reduce((sum, dept) => sum + Number(dept.hires[index] || 0), 0)),
      departures: data.months.map((_, index) => data.departments.reduce((sum, dept) => sum + Number(dept.departures[index] || 0), 0)),
      headcount: data.totals.headcount
    };
  }
  const department = data.departments.find(item => item.slug === selectedDepartment);
  return department ? {
    hires: department.hires,
    departures: department.departures,
    headcount: department.headcount
  } : { hires: [], departures: [], headcount: [] };
}

function dataTable(data, series) {
  const rows = data.months.map((month, index) =>
    "<tr><th scope=\"row\">" + escapeHtml(month) + "</th><td>" + Number(series.headcount[index] || 0) +
    "</td><td>" + Number(series.hires[index] || 0) + "</td><td>" + Number(series.departures[index] || 0) + "</td></tr>"
  ).join("");
  return "<details class=\"chart-data\"><summary>View accessible data table</summary><div class=\"chart-data-scroll\"><table><caption class=\"sr-only\">Monthly headcount, hires and departures</caption><thead><tr><th scope=\"col\">Month</th><th scope=\"col\">Headcount</th><th scope=\"col\">Hires</th><th scope=\"col\">Departures</th></tr></thead><tbody>" + rows + "</tbody></table></div></details>";
}

function render(result) {
  const target = document.getElementById("headcount-chart");
  if (!target) return;
  if (chart) { chart.destroy(); chart = null; }
  if (!result || result.error) {
    target.innerHTML = result?.error
      ? "<div class=\"error-box\" role=\"alert\">" + escapeHtml(result.error.message) + "</div>"
      : "<div class=\"state-message\">Headcount data is loading…</div>";
    return;
  }
  const data = result.data;
  if (!data || !Array.isArray(data.months) || !data.months.length || !Array.isArray(data.departments) || !data.departments.length) {
    target.innerHTML = "<div class=\"state-message\"><div><strong>No headcount data available</strong>There are no monthly workforce movement records for this period.</div></div>";
    return;
  }
  if (selectedDepartment !== "all" && !data.departments.some(item => item.slug === selectedDepartment)) selectedDepartment = "all";
  const options = '<option value="all">All departments</option>' + data.departments.map(dept =>
    '<option value="' + escapeHtml(dept.slug) + '"' + (selectedDepartment === dept.slug ? " selected" : "") + ">" + escapeHtml(dept.name) + "</option>"
  ).join("");
  const series = seriesFor(data);
  const scope = selectedDepartment === "all" ? "all departments" : data.departments.find(item => item.slug === selectedDepartment).name;
  const summary = "Showing hires and departures for " + scope + ". Latest headcount is " + Number(series.headcount[series.headcount.length - 1] || 0) + ".";
  target.innerHTML =
    '<div class="chart-toolbar"><label for="headcount-department">Department</label><select id="headcount-department" class="chart-select">' + options + "</select></div>" +
    '<div class="chart-plot"><canvas id="headcount-canvas" role="img" aria-label="Grouped monthly bar chart of hires and departures" aria-describedby="headcount-summary"></canvas></div>' +
    '<p id="headcount-summary" class="chart-accessible-summary">' + escapeHtml(summary) + "</p>" +
    dataTable(data, series);
  target.querySelector("#headcount-department").addEventListener("change", event => {
    selectedDepartment = event.target.value;
    render({ data: latestData, error: null });
  });
  if (typeof window.Chart === "function") {
    const context = target.querySelector("#headcount-canvas").getContext("2d");
    chart = new window.Chart(context, {
      type: "bar",
      data: {
        labels: data.months,
        datasets: [
          { label: "Hires", data: series.hires, backgroundColor: BLUE, borderColor: BLUE, borderWidth: 1, borderRadius: 5, maxBarThickness: 28 },
          { label: "Departures", data: series.departures, backgroundColor: ORANGE, borderColor: ORANGE, borderWidth: 1, borderRadius: 5, maxBarThickness: 28, borderDash: [4, 2] }
        ]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        animation: window.matchMedia("(prefers-reduced-motion: reduce)").matches ? false : { duration: 280 },
        interaction: { mode: "index", intersect: false },
        plugins: {
          legend: { position: "bottom", labels: { usePointStyle: true, pointStyle: "rectRounded", padding: 18, color: "#596574", font: { family: "Manrope", size: 13, weight: "600" } } },
          tooltip: { titleFont: { family: "Manrope", size: 13 }, bodyFont: { family: "Manrope", size: 13 }, callbacks: { label: context => context.dataset.label + ": " + context.parsed.y } }
        },
        scales: {
          x: { grid: { display: false }, ticks: { color: "#596574", maxRotation: 0, autoSkip: true, font: { family: "Manrope", size: 12 } } },
          y: { beginAtZero: true, ticks: { precision: 0, color: "#596574", font: { family: "IBM Plex Mono", size: 12 } }, grid: { color: "#E7EBF0" }, title: { display: true, text: "Employees", color: "#596574", font: { family: "Manrope", size: 12, weight: "600" } } }
        }
      }
    });
  } else {
    target.querySelector(".chart-plot").innerHTML = '<div class="state-message">The chart library could not be loaded. Use the accessible data table below.</div>';
  }
}

function onData(event) {
  const result = event.detail?.["/metrics/headcount"];
  latestData = result?.data || null;
  render(result);
}

document.addEventListener("wfa:data-ready", onData);
document.addEventListener("wfa:tab-change", event => {
  if (event.detail?.tab === "overview") onData({ detail: event.detail.data || {} });
});
