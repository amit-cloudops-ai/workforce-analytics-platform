const DEFAULT_CONFIG = Object.freeze({
  apiBaseUrl: "",
  cognitoDomain: "",
  clientId: "",
  userPoolId: "",
  region: "ap-south-1",
  redirectUri: window.location.origin + window.location.pathname,
  logoutUri: window.location.origin + window.location.pathname,
  scopes: ["openid", "email", "profile"],
  allowedGroups: ["HR_Admin", "Leadership"]
});

export async function loadConfig() {
  const params = new URLSearchParams(window.location.search);
  const mock = params.get("mock") === "1";
  if (mock) return Object.freeze({ ...DEFAULT_CONFIG, mock: true });
  try {
    const response = await fetch("./config.json", { cache: "no-store", credentials: "same-origin" });
    if (!response.ok) throw new Error("config.json is not available");
    const config = await response.json();
    return Object.freeze({ ...DEFAULT_CONFIG, ...config, mock: false });
  } catch {
    return Object.freeze({ ...DEFAULT_CONFIG, mock: false, configMissing: true });
  }
}

export function isLiveConfigReady(config) {
  return Boolean(config && config.apiBaseUrl && config.cognitoDomain && config.clientId && config.userPoolId);
}
