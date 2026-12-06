const STORAGE = Object.freeze({
  state: "wfa.oauth.state",
  verifier: "wfa.oauth.verifier",
  idToken: "wfa.id_token",
  accessToken: "wfa.access_token",
  refreshToken: "wfa.refresh_token",
  expiresAt: "wfa.expires_at"
});

function randomString(length = 64) {
  const bytes = new Uint8Array(length);
  crypto.getRandomValues(bytes);
  return Array.from(bytes, value => value.toString(16).padStart(2, "0")).join("");
}

async function challengeFor(verifier) {
  const digest = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(verifier));
  const bytes = new Uint8Array(digest);
  let binary = "";
  bytes.forEach(value => { binary += String.fromCharCode(value); });
  return btoa(binary).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

function decodeJwt(token) {
  try {
    const part = token.split(".")[1].replace(/-/g, "+").replace(/_/g, "/");
    return JSON.parse(decodeURIComponent(Array.from(atob(part), char =>
      "%" + char.charCodeAt(0).toString(16).padStart(2, "0")).join("")));
  } catch {
    return null;
  }
}

function authUrl(config, path) {
  return config.cognitoDomain.replace(/\/$/, "") + path;
}

export class CognitoAuth {
  constructor(config) { this.config = config; }

  get idToken() { return sessionStorage.getItem(STORAGE.idToken); }
  get accessToken() { return sessionStorage.getItem(STORAGE.accessToken); }
  get expiresAt() { return Number(sessionStorage.getItem(STORAGE.expiresAt) || 0); }

  async beginLogin() {
    const verifier = randomString(48);
    const state = randomString(24);
    sessionStorage.setItem(STORAGE.verifier, verifier);
    sessionStorage.setItem(STORAGE.state, state);
    const challenge = await challengeFor(verifier);
    const url = new URL(authUrl(this.config, "/oauth2/authorize"));
    url.search = new URLSearchParams({
      response_type: "code",
      client_id: this.config.clientId,
      redirect_uri: this.config.redirectUri,
      scope: (this.config.scopes || ["openid", "email", "profile"]).join(" "),
      code_challenge_method: "S256",
      code_challenge: challenge,
      state
    }).toString();
    window.location.assign(url.toString());
  }

  async handleCallback() {
    const params = new URLSearchParams(window.location.search);
    const code = params.get("code");
    if (!code) return false;
    const returnedState = params.get("state");
    const expectedState = sessionStorage.getItem(STORAGE.state);
    const verifier = sessionStorage.getItem(STORAGE.verifier);
    sessionStorage.removeItem(STORAGE.state);
    sessionStorage.removeItem(STORAGE.verifier);
    if (!returnedState || !expectedState || returnedState !== expectedState || !verifier) {
      throw new Error("The sign-in response could not be verified. Please try again.");
    }
    const body = new URLSearchParams({
      grant_type: "authorization_code",
      client_id: this.config.clientId,
      code,
      redirect_uri: this.config.redirectUri,
      code_verifier: verifier
    });
    const response = await fetch(authUrl(this.config, "/oauth2/token"), {
      method: "POST",
      headers: { "Content-Type": "application/x-www-form-urlencoded" },
      body
    });
    if (!response.ok) throw new Error("Sign-in could not be completed. Please try again.");
    this.storeTokens(await response.json());
    window.history.replaceState({}, document.title, window.location.pathname);
    return true;
  }

  storeTokens(tokens) {
    if (!tokens.id_token || !tokens.access_token) throw new Error("The identity provider returned an incomplete token response.");
    const claims = decodeJwt(tokens.id_token);
    if (!claims || claims.aud !== this.config.clientId || claims.iss !== "https://cognito-idp." + this.config.region + ".amazonaws.com/" + this.config.userPoolId) {
      throw new Error("The identity token does not match the configured user pool.");
    }
    sessionStorage.setItem(STORAGE.idToken, tokens.id_token);
    sessionStorage.setItem(STORAGE.accessToken, tokens.access_token);
    if (tokens.refresh_token) sessionStorage.setItem(STORAGE.refreshToken, tokens.refresh_token);
    sessionStorage.setItem(STORAGE.expiresAt, String(Date.now() + Number(tokens.expires_in || 3600) * 1000));
  }

  async ensureFreshToken() {
    if (!this.idToken) return null;
    if (this.expiresAt > Date.now() + 60000) return this.idToken;
    const refreshToken = sessionStorage.getItem(STORAGE.refreshToken);
    if (!refreshToken) { this.clear(); return null; }
    const response = await fetch(authUrl(this.config, "/oauth2/token"), {
      method: "POST",
      headers: { "Content-Type": "application/x-www-form-urlencoded" },
      body: new URLSearchParams({
        grant_type: "refresh_token",
        client_id: this.config.clientId,
        refresh_token: refreshToken
      })
    });
    if (!response.ok) { this.clear(); return null; }
    const tokens = await response.json();
    const claims = decodeJwt(tokens.id_token || this.idToken);
    if (!claims || claims.aud !== this.config.clientId) { this.clear(); return null; }
    sessionStorage.setItem(STORAGE.idToken, tokens.id_token || this.idToken);
    sessionStorage.setItem(STORAGE.accessToken, tokens.access_token || this.accessToken);
    sessionStorage.setItem(STORAGE.expiresAt, String(Date.now() + Number(tokens.expires_in || 3600) * 1000));
    return this.idToken;
  }

  currentUser() {
    const claims = decodeJwt(this.idToken);
    if (!claims) return null;
    return {
      name: claims.name || claims.email || "Workforce user",
      email: claims.email || "",
      groups: (() => {
        const raw = claims["cognito:groups"];
        if (Array.isArray(raw)) return raw;
        if (typeof raw !== "string") return [];
        try {
          const parsed = JSON.parse(raw);
          return Array.isArray(parsed) ? parsed : raw.split(/[ ,]+/);
        } catch {
          return raw.split(/[ ,]+/);
        }
      })()
    };
  }

  isAuthorised() {
    const user = this.currentUser();
    return Boolean(user && user.groups.some(group => (this.config.allowedGroups || ["HR_Admin", "Leadership"]).includes(group)));
  }

  clear() {
    Object.values(STORAGE).forEach(key => sessionStorage.removeItem(key));
  }

  logout() {
    this.clear();
    if (!this.config.cognitoDomain || !this.config.clientId) {
      window.location.assign(window.location.pathname);
      return;
    }
    const url = new URL(authUrl(this.config, "/logout"));
    url.search = new URLSearchParams({
      client_id: this.config.clientId,
      logout_uri: this.config.logoutUri
    }).toString();
    window.location.assign(url.toString());
  }
}
