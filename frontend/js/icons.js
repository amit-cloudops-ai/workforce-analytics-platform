const ICONS = Object.freeze({
  overview: "https://useanimations.com/icons/grid/grid.svg",
  attrition: "https://useanimations.com/icons/alert-circle/alert-circle.svg",
  org: "https://useanimations.com/icons/users/users.svg",
  refresh: "https://useanimations.com/icons/refresh/refresh.svg",
  menu: "https://useanimations.com/icons/menu/menu.svg",
  logout: "https://useanimations.com/icons/log-out/log-out.svg",
  search: "https://useanimations.com/icons/search-to-x/search.svg",
  calendar: "https://useanimations.com/icons/check-circle/check-circle.svg",
  server: "https://useanimations.com/icons/server/server.svg"
});

export function icon(name, className = "") {
  const src = ICONS[name];
  if (!src) return "";
  return '<img class="nav-icon ' + className + '" src="' + src + '" alt="" aria-hidden="true" loading="lazy" decoding="async">';
}
