const appRoot = document.getElementById("app");
const mobileViewport = window.matchMedia("(max-width: 760px)");
let drawerWasOpen = false;

function focusFirstNavigationItem() {
  window.setTimeout(() => {
    const sidebar = document.getElementById("sidebar");
    if (!mobileViewport.matches || !sidebar?.classList.contains("is-open")) return;
    sidebar.inert = false;
    sidebar.setAttribute("aria-hidden", "false");
    const firstNavigationItem = sidebar.querySelector("button[data-tab]");
    console.log("WFA mobile focus attempt", { hasTarget: Boolean(firstNavigationItem), inert: sidebar.inert, visibility: getComputedStyle(sidebar).visibility });
    firstNavigationItem?.focus({ preventScroll: true });
    console.log("WFA mobile focus result", document.activeElement === firstNavigationItem);
  }, 0);
}

function syncMobileNavigation() {
  const sidebar = document.getElementById("sidebar");
  const menu = document.getElementById("menu-button");
  if (!sidebar || !menu) return;

  menu.setAttribute("aria-controls", "sidebar");
  if (!mobileViewport.matches) {
    sidebar.inert = false;
    sidebar.removeAttribute("aria-hidden");
    drawerWasOpen = false;
    return;
  }

  const open = sidebar.classList.contains("is-open");
  sidebar.inert = !open;
  sidebar.setAttribute("aria-hidden", String(!open));
  menu.setAttribute("aria-expanded", String(open));
  menu.setAttribute("aria-label", open ? "Close navigation" : "Open navigation");

  if (open && !drawerWasOpen) {
    focusFirstNavigationItem();
  } else if (!open && drawerWasOpen) {
    menu.focus();
  }
  drawerWasOpen = open;
}

function enhanceScrollableRegions() {
  const regions = [
    [".attrition-scroll", "Scrollable attrition review table"],
    [".chart-data-scroll", "Scrollable chart data table"],
    [".org-canvas-wrap", "Scrollable organisation chart"]
  ];
  regions.forEach(([selector, label]) => {
    document.querySelectorAll(selector).forEach(region => {
      region.setAttribute("role", "region");
      region.setAttribute("aria-label", label);
      if (!region.hasAttribute("tabindex")) region.setAttribute("tabindex", "0");
    });
  });
}

function enhanceDynamicContent() {
  enhanceScrollableRegions();
  document.querySelectorAll(".chart-accessible-summary").forEach(summary => {
    summary.setAttribute("aria-live", "polite");
  });
  document.querySelectorAll(".org-search-status").forEach(status => {
    status.setAttribute("role", "status");
    status.setAttribute("aria-live", "polite");
  });
  document.querySelectorAll("#main-content h1").forEach(heading => {
    if (!heading.hasAttribute("tabindex")) heading.setAttribute("tabindex", "-1");
  });
  document.querySelectorAll("button:not([type])").forEach(button => {
    button.setAttribute("type", "button");
  });
}

document.addEventListener("click", event => {
  if (event.target.closest?.("#menu-button")) {
    focusFirstNavigationItem();
    return;
  }
  if (event.target.closest?.("[data-tab]")) {
    window.setTimeout(() => {
      document.querySelector("#main-content h1")?.focus({ preventScroll: true });
    }, 0);
  }
});

document.addEventListener("keydown", event => {
  if (event.key !== "Escape" || !mobileViewport.matches) return;
  const sidebar = document.getElementById("sidebar");
  if (!sidebar?.classList.contains("is-open")) return;
  sidebar.classList.remove("is-open");
  syncMobileNavigation();
  document.getElementById("menu-button")?.focus();
});

function observeApp() {
  if (!appRoot) return;
  const observer = new MutationObserver(() => {
    syncMobileNavigation();
    enhanceDynamicContent();
  });
  observer.observe(appRoot, {
    childList: true,
    subtree: true,
    attributes: true,
    attributeFilter: ["class"]
  });
  syncMobileNavigation();
  enhanceDynamicContent();
}

mobileViewport.addEventListener?.("change", syncMobileNavigation);
observeApp();
