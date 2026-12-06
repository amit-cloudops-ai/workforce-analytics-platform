const MOCK_ENDPOINTS = Object.freeze({
  "/metrics/headcount": "metrics-headcount.json",
  "/metrics/leave": "metrics-leave.json",
  "/metrics/funnel": "metrics-funnel.json",
  "/attrition/top10": "attrition-top10.json",
  "/org/tree": "org-tree.json",
  "/system/health": "system-health.json"
});

export class ApiClient {
  constructor(config, auth) {
    this.config = config;
    this.auth = auth;
  }

  async get(path, params = {}) {
    if (!Object.prototype.hasOwnProperty.call(MOCK_ENDPOINTS, path)) {
      throw new Error("Unsupported API route: " + path);
    }
    if (this.config.mock) {
      const query = new URLSearchParams(params).toString();
      const response = await fetch("./mock/" + MOCK_ENDPOINTS[path] + (query ? "?_" + encodeURIComponent(query) : ""), { cache: "no-store" });
      if (!response.ok) throw new Error("Mock data could not be loaded.");
      return response.json();
    }
    const token = await this.auth.ensureFreshToken();
    if (!token) throw new Error("Your session has expired. Sign in again.");
    const url = new URL(this.config.apiBaseUrl.replace(/\/$/, "") + path);
    Object.entries(params).forEach(([key, value]) => {
      if (value !== undefined && value !== null && value !== "") url.searchParams.set(key, String(value));
    });
    const response = await fetch(url, {
      headers: { Authorization: "Bearer " + token, Accept: "application/json" },
      cache: "no-store"
    });
    if (response.status === 401) {
      this.auth.clear();
      throw new Error("Your session has expired. Sign in again.");
    }
    if (response.status === 403) throw new Error("Your account does not have permission to view this workforce data.");
    if (!response.ok) throw new Error("The service is temporarily unavailable. Please retry.");
    return response.json();
  }

  async dashboard() {
    const paths = Object.keys(MOCK_ENDPOINTS);
    const results = await Promise.allSettled(paths.map(path => this.get(path)));
    return Object.fromEntries(paths.map((path, index) => [
      path,
      results[index].status === "fulfilled"
        ? { data: results[index].value, error: null }
        : { data: null, error: results[index].reason }
    ]));
  }
}
