const BLUE = "#0057B8";
const ORANGE = "#B45100";
let chart = null;

const escapeHtml = value => String(value ?? "").replace(/[&<>"']/g, char => ({
  "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
})[char]);

function render(result) {
  const target = document.getElementById("leave-chart");
  if (!target) return;
  if (chart) { chart.destroy(); chart = null; }
  if (!result || result.error) {
    target.innerHTML = result?.error
      ? "<div class=\"error-box\" role=\"alert\">" + escapeHtml(result.error.message) + "</div>"
      : "<div class=\"state-message\">Leave utilisation is loading…</div>";
    return;
  }
  const data = result.data;
  if (!data || !Array.isArray(data.departments) || !data.departments.length) {
    target.innerHTML = "<div class=\"state-message\"><div><strong>No leave data available</strong>There are no leave utilisation records for this reporting month.</div></div>";
    return;
  }
  const departments = data.departments;
  const current = departments.map(item => Number(item.utilisation_pct || 0));
  const average = departments.map(item => Number(item.three_month_avg_pct || 0));
  const rows = departments.map(item =>
    "<tr><th scope=\"row\">" + escapeHtml(item.name) + "</th><td>" + Number(item.utilisation_pct || 0).toFixed(1) + "%</td><td>" + Number(item.three_month_avg_pct || 0).toFixed(1) + "%</td></tr>"
  ).join("");
  const mean = current.length ? current.reduce((sum, value) => sum + value, 0) / current.length : 0;
  const summary = "Average current leave utilisation across departments is " + mean.toFixed(1) + " percent. The comparison is against each department's three-month average.";
  const period = document.getElementById("leave-period");
  if (period) period.textContent = data.month || "—";
  target.innerHTML =
    '<div class="chart-plot"><canvas id="leave-canvas" role="img" aria-label="Horizontal grouped bar chart comparing current leave utilisation with the three-month average" aria-describedby="leave-summary"></canvas></div>' +
    '<p id="leave-summary" class="chart-accessible-summary">' + escapeHtml(summary) + "</p>" +
    '<details class="chart-data"><summary>View accessible data table</summary><div class="chart-data-scroll"><table><caption class="sr-only">Leave utilisation by department</caption><thead><tr><th scope="col">Department</th><th scope="col">Current month</th><th scope="col">3-month average</th></tr></thead><tbody>' + rows + "</tbody></table></div></details>";
  if (typeof window.Chart === "function") {
    chart = new window.Chart(target.querySelector("#leave-canvas").getContext("2d"), {
      type: "bar",
      data: {
        labels: departments.map(item => item.name),
        datasets: [
          { label: "Current month", data: current, backgroundColor: BLUE, borderColor: BLUE, borderWidth: 1, borderRadius: 4, barPercentage: .72, categoryPercentage: .72 },
          { label: "3-month average", data: average, backgroundColor: ORANGE, borderColor: ORANGE, borderWidth: 1, borderRadius: 4, barPercentage: .72, categoryPercentage: .72 }
        ]
      },
      options: {
        indexAxis: "y",
        responsive: true,
        maintainAspectRatio: false,
        animation: window.matchMedia("(prefers-reduced-motion: reduce)").matches ? false : { duration: 280 },
        interaction: { mode: "index", intersect: false },
        plugins: {
          legend: { position: "bottom", labels: { usePointStyle: true, padding: 16, color: "#596574", font: { family: "Manrope", size: 13, weight: "600" } } },
          tooltip: { titleFont: { family: "Manrope", size: 13 }, bodyFont: { family: "Manrope", size: 13 }, callbacks: { label: context => context.dataset.label + ": " + Number(context.parsed.x).toFixed(1) + "%" } }
        },
        scales: {
          x: { beginAtZero: true, max: 100, ticks: { color: "#596574", callback: value => value + "%", font: { family: "IBM Plex Mono", size: 12 } }, grid: { color: "#E7EBF0" } },
          y: { grid: { display: false }, ticks: { color: "#596574", font: { family: "Manrope", size: 12 } } }
        }
      }
    });
  } else {
    target.querySelector(".chart-plot").innerHTML = '<div class="state-message">The chart library could not be loaded. Use the accessible data table below.</div>';
  }
}

function onData(event) {
  render(event.detail?.["/metrics/leave"]);
}

document.addEventListener("wfa:data-ready", onData);
document.addEventListener("wfa:tab-change", event => {
  if (event.detail?.tab === "overview") onData({ detail: event.detail.data || {} });
});
