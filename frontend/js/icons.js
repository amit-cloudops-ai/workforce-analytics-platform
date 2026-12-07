const ICONS = Object.freeze(Object.fromEntries(
  ["overview", "attrition", "org", "refresh", "menu", "logout", "search", "calendar", "server"]
    .map(name => [name, "./icons/" + name + ".svg"])
));

export function icon(name, className = "") {
  const src = ICONS[name];
  if (!src) return "";
  return '<img class="nav-icon ' + className + '" src="' + src + '" alt="" aria-hidden="true" loading="lazy" decoding="async">';
}
