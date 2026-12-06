const BAND_COLORS = ["#315F88", "#B56A20", "#A33A3A"];
let chart = null;

const escapeHtml = value => String(value ?? "").replace(/[&<>"']/g, char => ({
  "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
})[char]);

const centerTotal = {
  id: "riskCenterTotal",
  afterDraw(instance) {
    const values = instance.data.datasets[0]?.data || [];
    const total = values.reduce((sum, value) => sum + Number(value || 0), 0);
    const context = instance.ctx;
    const x = (instance.chartArea.left + instance.chartArea.right) / 2;
    const y = (instance.chartArea.top + instance.chartArea.bottom) / 2;
    context.save();
    context.textAlign = "center";
    context.textBaseline = "middle";
    context.fillStyle = "#202833";
    context.font = "600 26px 'IBM Plex Mono', monospace";
    context.fillText(String(total), x, y - 7);
    context.fillStyle = "#596574";
    context.font = "600 11px Manrope, sans-serif";
    context.fillText("EMPLOYEES", x, y + 16);
    context.restore();
  }
};

function render(result) {
  const target = document.getElementById("risk-chart");
  if (!target) return;
  if (chart) { chart.destroy(); chart = null; }
  if (!result || result.error) {
    target.innerHTML = result?.error
      ? "<div class=\"error-box\" role=\"alert\">" + escapeHtml(result.error.message) + "</div>"
      : "<div class=\"state-message\">Attrition distribution is loading…</div>";
    return;
  }
  const data = result.data;
  if (!data || !data.distribution || !data.thresholds) {
    target.innerHTML = "<div class=\"state-message\"><div><strong>No risk distribution available</strong>The API did not return band counts and thresholds.</div></div>";
    return;
  }
  const lowMax = Number(data.thresholds.low_max);
  const mediumMax = Number(data.thresholds.medium_max);
  const bands = [
    { key: "low", label: "Low", threshold: "≤ " + lowMax.toFixed(1) },
    { key: "medium", label: "Medium", threshold: "> " + lowMax.toFixed(1) + " to ≤ " + mediumMax.toFixed(1) },
    { key: "high", label: "High", threshold: "> " + mediumMax.toFixed(1) }
  ];
  const counts = bands.map(band => Number(data.distribution[band.key] || 0));
  const total = counts.reduce((sum, value) => sum + value, 0);
  const rows = bands.map((band, index) =>
    "<tr><th scope=\"row\">" + band.label + "</th><td>" + counts[index] + "</td><td>" + band.threshold + "</td></tr>"
  ).join("");
  const period = document.getElementById("risk-period");
  if (period) period.textContent = data.period || "—";
  const summary = "Risk distribution: " + counts[0] + " low, " + counts[1] + " medium and " + counts[2] + " high out of " + total + " active employees. Band cut-offs are supplied by the API.";
  target.innerHTML =
    '<div class="chart-plot"><canvas id="risk-canvas" role="img" aria-label="Doughnut chart of low, medium and high attrition risk distribution" aria-describedby="risk-summary"></canvas></div>' +
    '<p id="risk-summary" class="chart-accessible-summary">' + escapeHtml(summary) + "</p>" +
    '<details class="chart-data"><summary>View risk bands and thresholds</summary><div class="chart-data-scroll"><table><caption class="sr-only">Attrition risk band counts and API-provided score thresholds</caption><thead><tr><th scope="col">Risk band</th><th scope="col">Employees</th><th scope="col">Score threshold</th></tr></thead><tbody>' + rows + "</tbody></table></div></details>";
  if (typeof window.Chart === "function") {
    chart = new window.Chart(target.querySelector("#risk-canvas").getContext("2d"), {
      type: "doughnut",
      data: {
        labels: bands.map(band => band.label),
        datasets: [{
          data: counts,
          backgroundColor: BAND_COLORS,
          borderColor: "#FFFFFF",
          borderWidth: 3,
          hoverOffset: 5
        }]
      },
      plugins: [centerTotal],
      options: {
        responsive: true,
        maintainAspectRatio: false,
        cutout: "72%",
        animation: window.matchMedia("(prefers-reduced-motion: reduce)").matches ? false : { duration: 280 },
        plugins: {
          legend: { position: "bottom", labels: { usePointStyle: true, padding: 18, color: "#596574", font: { family: "Manrope", size: 13, weight: "600" } } },
          tooltip: {
            titleFont: { family: "Manrope", size: 13 },
            bodyFont: { family: "Manrope", size: 13 },
            callbacks: {
              label: context => context.label + ": " + context.parsed + " (" + (total ? (context.parsed / total * 100).toFixed(1) : "0.0") + "%)"
            }
          }
        }
      }
    });
  } else {
    target.querySelector(".chart-plot").innerHTML = '<div class="state-message">The chart library could not be loaded. Use the accessible risk table below.</div>';
  }
}

function onData(event) { render(event.detail?.["/attrition/top10"]); }
document.addEventListener("wfa:data-ready", onData);
document.addEventListener("wfa:tab-change", event => {
  if (event.detail?.tab === "overview") onData({ detail: event.detail.data || {} });
});
