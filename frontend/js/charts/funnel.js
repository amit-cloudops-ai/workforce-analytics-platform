const FUNNEL_BLUE = "#315F88";
let chart = null;

const escapeHtml = value => String(value ?? "").replace(/[&<>"']/g, char => ({
  "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
})[char]);

const stageLabel = value => ({
  received: "Received",
  shortlisted: "Shortlisted",
  interviewed: "Interviewed",
  offered: "Offered",
  joined: "Joined"
}[value] || String(value).replace(/_/g, " ").replace(/\b\w/g, char => char.toUpperCase()));

const conversionPlugin = {
  id: "funnelConversionLabels",
  afterDatasetsDraw(instance) {
    const meta = instance.getDatasetMeta(0);
    const values = instance.data.datasets[0].conversion || [];
    const context = instance.ctx;
    context.save();
    context.font = "600 12px Manrope, sans-serif";
    context.textBaseline = "middle";
    meta.data.forEach((bar, index) => {
      const label = Number(values[index] || 0).toFixed(1) + "%";
      const width = context.measureText(label).width;
      const inside = bar.x + width + 14 > instance.chartArea.right;
      context.textAlign = inside ? "right" : "left";
      context.fillStyle = inside ? "#FFFFFF" : "#596574";
      context.fillText(label, inside ? bar.x - 9 : bar.x + 9, bar.y);
    });
    context.restore();
  }
};

function render(result) {
  const target = document.getElementById("funnel-chart");
  if (!target) return;
  if (chart) { chart.destroy(); chart = null; }
  if (!result || result.error) {
    target.innerHTML = result?.error
      ? "<div class=\"error-box\" role=\"alert\">" + escapeHtml(result.error.message) + "</div>"
      : "<div class=\"state-message\">Recruitment funnel is loading…</div>";
    return;
  }
  const data = result.data;
  if (!data || !Array.isArray(data.stages) || data.stages.length !== 5) {
    target.innerHTML = "<div class=\"state-message\"><div><strong>No recruitment funnel available</strong>The API did not return the five required cohort stages.</div></div>";
    return;
  }
  const stages = data.stages;
  const counts = stages.map(stage => Number(stage.count || 0));
  const conversions = stages.map(stage => Number(stage.conversion_from_previous_pct || 0));
  const rows = stages.map((stage, index) =>
    "<tr><th scope=\"row\">" + escapeHtml(stageLabel(stage.stage)) + "</th><td>" + counts[index] + "</td><td>" + conversions[index].toFixed(1) + "%</td></tr>"
  ).join("");
  const period = document.getElementById("funnel-period");
  if (period) period.textContent = data.month || "—";
  const summary = "The cohort starts with " + counts[0] + " received candidates and ends with " + counts[4] + " joined. Stage conversion percentages are measured from the preceding stage.";
  target.innerHTML =
    '<div class="chart-plot"><canvas id="funnel-canvas" role="img" aria-label="Horizontal recruitment funnel with five stages and conversion percentages" aria-describedby="funnel-summary"></canvas></div>' +
    '<p id="funnel-summary" class="chart-accessible-summary">' + escapeHtml(summary) + "</p>" +
    '<details class="chart-data"><summary>View accessible funnel data</summary><div class="chart-data-scroll"><table><caption class="sr-only">Recruitment funnel stage counts and conversion</caption><thead><tr><th scope="col">Stage</th><th scope="col">Candidates</th><th scope="col">Conversion</th></tr></thead><tbody>' + rows + "</tbody></table></div></details>";
  if (typeof window.Chart === "function") {
    chart = new window.Chart(target.querySelector("#funnel-canvas").getContext("2d"), {
      type: "bar",
      data: {
        labels: stages.map(stage => stageLabel(stage.stage)),
        datasets: [{
          label: "Candidates",
          data: counts,
          conversion: conversions,
          backgroundColor: ["#244F78", "#315F88", "#47769A", "#668DAA", "#91AFC2"],
          borderRadius: 5,
          borderSkipped: false,
          barPercentage: .72,
          categoryPercentage: .76
        }]
      },
      plugins: [conversionPlugin],
      options: {
        indexAxis: "y",
        responsive: true,
        maintainAspectRatio: false,
        animation: window.matchMedia("(prefers-reduced-motion: reduce)").matches ? false : { duration: 280 },
        plugins: {
          legend: { display: false },
          tooltip: {
            titleFont: { family: "Manrope", size: 13 },
            bodyFont: { family: "Manrope", size: 13 },
            callbacks: {
              label: context => "Candidates: " + context.parsed.x,
              afterLabel: context => "Conversion from previous: " + conversions[context.dataIndex].toFixed(1) + "%"
            }
          }
        },
        scales: {
          x: { beginAtZero: true, max: Math.max(1, counts[0] * 1.18), ticks: { precision: 0, color: "#596574", font: { family: "IBM Plex Mono", size: 12 } }, grid: { color: "#E7EBF0" } },
          y: { grid: { display: false }, ticks: { color: "#596574", font: { family: "Manrope", size: 13, weight: "600" } } }
        }
      }
    });
  } else {
    target.querySelector(".chart-plot").innerHTML = '<div class="state-message">The chart library could not be loaded. Use the accessible funnel table below.</div>';
  }
}

function onData(event) { render(event.detail?.["/metrics/funnel"]); }
document.addEventListener("wfa:data-ready", onData);
document.addEventListener("wfa:tab-change", event => {
  if (event.detail?.tab === "overview") onData({ detail: event.detail.data || {} });
});
