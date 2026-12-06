let rawRoot = null;
let hierarchyRoot = null;
let svg = null;
let group = null;
let zoom = null;
let layoutOffset = { x: 40, y: 80 };
let layoutSize = { width: 1200, height: 680, minX: 0, maxX: 0 };
let selectedId = null;

const escapeHtml = value => String(value ?? "").replace(/[&<>"']/g, char => ({
  "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
})[char]);

function injectStyles() {
  if (document.getElementById("wfa-org-styles")) return;
  const style = document.createElement("style");
  style.id = "wfa-org-styles";
  style.textContent = [
    ".org-toolbar{display:flex;flex-wrap:wrap;align-items:center;gap:10px;margin-bottom:16px}",
    ".org-search{display:flex;flex:1 1 280px;gap:8px;min-width:220px}",
    ".org-search input{width:100%;min-height:42px;padding:0 12px;border:1px solid #7C8A9A;border-radius:8px;background:#fff;color:#202833;font:500 14px Manrope,sans-serif}",
    ".org-action{min-height:40px;padding:0 12px;border:1px solid #7C8A9A;border-radius:8px;background:#fff;color:#202833;font:700 13px Manrope,sans-serif;cursor:pointer}",
    ".org-action:hover{background:#EEF1F5}",
    ".org-meta{margin-left:auto;color:#596574;font:500 12px 'IBM Plex Mono',monospace}",
    ".org-warnings{display:grid;gap:7px;margin:0 0 14px}",
    ".org-warning{padding:10px 13px;border:1px solid #E2BE91;border-radius:8px;background:#FFF8EF;color:#79420E;font-size:13px;line-height:1.5}",
    ".org-canvas-wrap{width:100%;height:min(70vh,720px);min-height:520px;overflow:auto;border:1px solid #E7EBF0;border-radius:12px;background:#FBFCFD;overscroll-behavior:contain}",
    ".org-canvas-wrap svg{display:block;max-width:none;touch-action:none}",
    ".org-link{fill:none;stroke:#CBD4DE;stroke-width:1.5}",
    ".org-node{cursor:pointer;outline:none}",
    ".org-node rect{fill:#fff;stroke:#C8D1DC;stroke-width:1.2;rx:9}",
    ".org-node:hover rect,.org-node:focus rect{stroke:#315F88;stroke-width:2.2}",
    ".org-node.is-selected rect{fill:#EAF0F6;stroke:#244F78;stroke-width:2.6}",
    ".org-node .node-name{fill:#202833;font:700 13px Manrope,sans-serif}",
    ".org-node .node-title{fill:#596574;font:500 12px Manrope,sans-serif}",
    ".org-node .node-department{fill:#778291;font:500 11px 'IBM Plex Mono',monospace}",
    ".org-node .node-toggle{fill:#315F88;font:700 13px Manrope,sans-serif}",
    ".org-legend{display:flex;flex-wrap:wrap;gap:16px;margin-top:12px;color:#596574;font-size:12px}",
    ".org-legend span{display:inline-flex;align-items:center;gap:7px}",
    ".org-legend i{width:9px;height:9px;border-radius:50%;background:#315F88}",
    ".org-search-status{min-height:22px;margin:0 0 10px;color:#596574;font-size:13px}",
    "@media(max-width:760px){.org-toolbar{align-items:stretch}.org-search{flex-basis:100%}.org-meta{width:100%;margin-left:0}.org-canvas-wrap{height:620px;min-height:480px}}"
  ].join("");
  document.head.appendChild(style);
}

function rawPathTo(root, predicate, path = []) {
  if (!root) return null;
  const next = path.concat(root);
  if (predicate(root)) return next;
  for (const child of root.children || []) {
    const found = rawPathTo(child, predicate, next);
    if (found) return found;
  }
  return null;
}

function visitAll(node, callback) {
  callback(node);
  const children = node.children || node._children || [];
  children.forEach(child => visitAll(child, callback));
}

function collapseAll(node) {
  if (node.children && node.children.length) {
    node.children.forEach(collapseAll);
    node._children = node.children;
    node.children = null;
  }
}

function expandAll(node) {
  if (node._children) {
    node.children = node._children;
    node._children = null;
  }
  (node.children || []).forEach(expandAll);
}

function visibleNodes() {
  return hierarchyRoot ? hierarchyRoot.descendants() : [];
}

function renderWarnings(warnings) {
  const target = document.getElementById("org-warnings");
  if (!target) return;
  target.innerHTML = (warnings || []).map(message =>
    '<div class="org-warning" role="note">' + escapeHtml(message) + '</div>'
  ).join("");
}

function updateTree() {
  if (!hierarchyRoot || !svg || !group || !window.d3) return;
  const d3 = window.d3;
  const treeLayout = d3.tree().nodeSize([62, 246]);
  treeLayout(hierarchyRoot);
  const nodes = visibleNodes();
  const links = hierarchyRoot.links();
  const minX = d3.min(nodes, node => node.x) || 0;
  const maxX = d3.max(nodes, node => node.x) || 0;
  const maxY = d3.max(nodes, node => node.y) || 0;
  const height = Math.max(520, maxX - minX + 160);
  const width = Math.max(1120, maxY + 330);
  layoutOffset = { x: 54, y: 80 - minX };
  layoutSize = { width, height, minX, maxX };
  svg.attr("viewBox", "0 0 " + width + " " + height)
    .attr("width", width)
    .attr("height", height);

  const linkGenerator = d3.linkHorizontal()
    .x(point => point.x)
    .y(point => point.y);
  group.selectAll(".org-link")
    .data(links, link => link.target.data.employee_id)
    .join("path")
    .attr("class", "org-link")
    .attr("d", link => linkGenerator({
      source: { x: link.source.y + layoutOffset.x + 194, y: link.source.x + layoutOffset.y },
      target: { x: link.target.y + layoutOffset.x, y: link.target.x + layoutOffset.y }
    }));

  const node = group.selectAll(".org-node")
    .data(nodes, item => item.data.employee_id)
    .join(
      enter => {
        const item = enter.append("g").attr("class", "org-node");
        item.append("rect").attr("x", 0).attr("y", -25).attr("width", 194).attr("height", 50);
        item.append("text").attr("class", "node-name").attr("x", 12).attr("y", -8);
        item.append("text").attr("class", "node-title").attr("x", 12).attr("y", 9);
        item.append("text").attr("class", "node-department").attr("x", 12).attr("y", 21);
        item.append("text").attr("class", "node-toggle").attr("x", 178).attr("y", 4).attr("text-anchor", "middle");
        return item;
      },
      update => update,
      exit => exit.remove()
    )
    .attr("transform", item => "translate(" + (item.y + layoutOffset.x) + "," + (item.x + layoutOffset.y) + ")")
    .attr("tabindex", 0)
    .attr("role", "button")
    .attr("aria-label", item => item.data.name + ", " + item.data.title + ", " + item.data.department + (item.children ? ", expanded" : item._children ? ", collapsed" : ", no direct reports"))
    .attr("aria-expanded", item => item.children ? "true" : item._children ? "false" : null)
    .classed("is-selected", item => item.data.employee_id === selectedId);

  node.select(".node-name").text(item => String(item.data.name || "").length > 24 ? String(item.data.name).slice(0, 22) + "…" : item.data.name);
  node.select(".node-title").text(item => String(item.data.title || "").length > 27 ? String(item.data.title).slice(0, 25) + "…" : item.data.title);
  node.select(".node-department").text(item => String(item.data.department || "").toUpperCase());
  node.select(".node-toggle").text(item => item.children ? "−" : item._children ? "+" : "");

  node.selectAll("title").data(item => [item]).join("title")
    .text(item => item.data.name + " · " + item.data.title + " · " + item.data.employee_id);

  node.on("click", (event, item) => {
    event.stopPropagation();
    toggleNode(item);
  }).on("keydown", (event, item) => {
    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      toggleNode(item);
    }
  });
}

function toggleNode(node) {
  if (node.children && node.children.length) {
    node._children = node.children;
    node.children = null;
  } else if (node._children) {
    node.children = node._children;
    node._children = null;
  }
  updateTree();
}

function focusNode(node) {
  if (!node || !svg || !zoom) return;
  const d3 = window.d3;
  const container = document.querySelector(".org-canvas-wrap");
  const scale = 1;
  const x = node.y + layoutOffset.x;
  const y = node.x + layoutOffset.y;
  const viewportWidth = container?.clientWidth || 900;
  const viewportHeight = container?.clientHeight || 620;
  const transform = d3.zoomIdentity
    .translate(viewportWidth / 2 - x * scale, viewportHeight / 2 - y * scale)
    .scale(scale);
  svg.transition().duration(window.matchMedia("(prefers-reduced-motion: reduce)").matches ? 0 : 250).call(zoom.transform, transform);
  if (container) {
    container.scrollLeft = Math.max(0, x - viewportWidth / 2);
    container.scrollTop = Math.max(0, y - viewportHeight / 2);
  }
}

function searchEmployee() {
  const input = document.getElementById("org-search-input");
  const status = document.getElementById("org-search-status");
  const query = String(input?.value || "").trim().toLocaleLowerCase();
  if (!query) {
    selectedId = null;
    updateTree();
    if (status) status.textContent = "Search by employee name or ID.";
    return;
  }
  const path = rawPathTo(rawRoot, node =>
    String(node.name || "").toLocaleLowerCase().includes(query) ||
    String(node.employee_id || "").toLocaleLowerCase().includes(query)
  );
  if (!path) {
    selectedId = null;
    updateTree();
    if (status) status.textContent = "No employee matched “" + input.value + "”.";
    return;
  }
  const ids = new Set(path.map(node => node.employee_id));
  visitAll(hierarchyRoot, node => {
    if (ids.has(node.data.employee_id) && node._children) {
      node.children = node._children;
      node._children = null;
    }
  });
  selectedId = path[path.length - 1].employee_id;
  updateTree();
  const match = visibleNodes().find(node => node.data.employee_id === selectedId);
  if (status) status.textContent = "Showing " + match.data.name + " · " + match.data.title + ".";
  focusNode(match);
  svg.selectAll(".org-node").filter(item => item.data.employee_id === selectedId).node()?.focus({ preventScroll: true });
}

function mount(data) {
  const target = document.getElementById("org-chart");
  if (!target) return;
  if (!data || data.error) {
    target.innerHTML = data?.error
      ? '<div class="error-box" role="alert">' + escapeHtml(data.error.message) + '</div>'
      : '<div class="state-message">Organisation structure is loading…</div>';
    return;
  }
  if (!data.data?.root) {
    target.innerHTML = '<div class="state-message"><div><strong>No organisation structure available</strong>The API did not return a root employee.</div></div>';
    return;
  }
  if (!window.d3) {
    target.innerHTML = '<div class="error-box" role="alert">D3 could not be loaded. The organisation chart is unavailable; refresh the page to retry.</div>';
    return;
  }
  injectStyles();
  rawRoot = JSON.parse(JSON.stringify(data.data.root));
  hierarchyRoot = window.d3.hierarchy(rawRoot, node => node.children);
  selectedId = null;
  const count = Number(data.data.employee_count || hierarchyRoot.descendants().length);
  target.innerHTML =
    '<div class="org-toolbar">' +
      '<div class="org-search"><input id="org-search-input" type="search" placeholder="Find employee by name or ID" aria-label="Find employee by name or employee ID"><button id="org-search-button" class="org-action" type="button">Find</button></div>' +
      '<button id="org-expand-all" class="org-action" type="button">Expand all</button>' +
      '<button id="org-collapse-all" class="org-action" type="button">Collapse all</button>' +
      '<button id="org-zoom-in" class="org-action" type="button" aria-label="Zoom in">Zoom in</button>' +
      '<button id="org-zoom-out" class="org-action" type="button" aria-label="Zoom out">Zoom out</button>' +
      '<button id="org-fit" class="org-action" type="button">Reset view</button>' +
      '<span class="org-meta">' + count + ' active employees</span>' +
    '</div>' +
    '<p id="org-search-status" class="org-search-status" aria-live="polite">Search by employee name or ID. Select a node to expand or collapse its reports.</p>' +
    '<div id="org-warnings" class="org-warnings" aria-live="polite"></div>' +
    '<div class="org-canvas-wrap"><svg id="org-svg" role="group" aria-label="Interactive organisation hierarchy. Use the controls to search, expand, collapse, zoom and pan."></svg></div>' +
    '<div class="org-legend"><span><i></i> Reporting line</span><span>Click or press Enter on a person to expand or collapse their direct reports</span></div>';
  renderWarnings(data.data.warnings);
  svg = window.d3.select("#org-svg");
  group = svg.append("g");
  zoom = window.d3.zoom().scaleExtent([0.12, 1.8]).on("zoom", event => group.attr("transform", event.transform));
  svg.call(zoom).on("dblclick.zoom", null);
  updateTree();
  const search = () => searchEmployee();
  document.getElementById("org-search-button").addEventListener("click", search);
  document.getElementById("org-search-input").addEventListener("keydown", event => {
    if (event.key === "Enter") search();
    if (event.key === "Escape") {
      event.currentTarget.value = "";
      searchEmployee();
    }
  });
  document.getElementById("org-expand-all").addEventListener("click", () => {
    expandAll(hierarchyRoot);
    updateTree();
  });
  document.getElementById("org-collapse-all").addEventListener("click", () => {
    collapseAll(hierarchyRoot);
    updateTree();
  });
  document.getElementById("org-fit").addEventListener("click", () => {
    const container = document.querySelector(".org-canvas-wrap");
    svg.transition().duration(window.matchMedia("(prefers-reduced-motion: reduce)").matches ? 0 : 250).call(zoom.transform, window.d3.zoomIdentity);
    container.scrollTo({ left: 0, top: 0, behavior: window.matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
  });  const transitionDuration = window.matchMedia("(prefers-reduced-motion: reduce)").matches ? 0 : 180;
  document.getElementById("org-zoom-in").addEventListener("click", () => svg.transition().duration(transitionDuration).call(zoom.scaleBy, 1.2));
  document.getElementById("org-zoom-out").addEventListener("click", () => svg.transition().duration(transitionDuration).call(zoom.scaleBy, 0.8));
}

function onData(event) {
  const result = event.detail?.["/org/tree"];
  mount(result);
}

document.addEventListener("wfa:data-ready", onData);
document.addEventListener("wfa:org-ready", event => mount(event.detail));
document.addEventListener("wfa:tab-change", event => {
  if (event.detail?.tab === "org") onData({ detail: event.detail.data || {} });
});
