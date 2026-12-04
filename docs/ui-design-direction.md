# WFA-007 — Workforce dashboard visual direction

**Status:** APPROVED — Direction A: Executive Signal  
**Approved by:** Amit, project lead  
**Approval date:** 2026-12-04  
**V1 theme:** Light mode only  
**Audience:** HR Admin and Leadership  
**Product goal:** Turn workforce data into a clear, trusted operational picture. The dashboard should feel precise, credible and easy to scan—not like a generic admin template or an infrastructure monitoring console.

The project lead selected Direction A. This decision supersedes the earlier recommendation for Direction B. Direction B and C remain recorded as rejected alternatives only; they are not implementation options for v1. A dark theme is explicitly out of scope.

## Shared experience principles

- Prioritise workforce context and decision clarity over decorative charts.
- Put the reporting period, data freshness and limitations close to each relevant insight.
- Use a consistent 8px spacing scale, clear hierarchy and generous whitespace.
- Use one primary action per view; avoid competing calls to action.
- Design mobile-first for 360px widths as well as desktop.
- Meet WCAG 2.2 AA contrast and keyboard requirements.
- Never use colour as the only signal: pair risk bands and chart series with labels, legends, patterns or direct values.
- Keep attrition language neutral and explanatory. A heuristic score is a review signal, not a prediction or employment decision.
- Use real product data shapes and realistic empty/loading/error states. No lorem ipsum or fabricated production claims.
- Do not use green as a brand, primary, secondary or chart-series accent. Use neutral semantic treatment and explicit text for system states.
- No dark theme, dark dashboard surface, dark-mode toggle or dark-theme tokens in v1.

---

## Selected direction — A: Executive Signal

<badge>APPROVED FOR V1</badge>

**Mood:** Precise, composed, light, neutral and boardroom-ready.

### Light palette

| Token | Value | Use |
|---|---|---|
| Canvas | `#F6F7F9` | App background; cool near-white |
| Surface | `#FFFFFF` | Panels, tables, dialogs and cards |
| Primary ink | `#202833` | Headings and primary text |
| Secondary text | `#596574` | Body copy, labels and metadata |
| Primary accent | `#416B95` | Primary actions, links, selected navigation and key series |
| Secondary accent | `#92501F` | Secondary emphasis and comparison series |
| Alert | `#A33A3A` | High-severity states, always paired with text/icon |
| Quiet divider | `#DCE1E7` | Decorative separators and chart grid lines only; never the sole cue for an interactive boundary |
| Control boundary | `#7C8A9A` | Interactive control boundaries and component edges that must be visually identifiable |
| Subtle surface | `#EEF1F5` | Hover, selected and quiet information backgrounds |

**Explicit exclusions:** green branding, green primary CTA, green navigation, dark backgrounds, dark cards, dark theme, and decorative gradients.

### Contrast verification

WCAG contrast ratios were calculated using the WCAG relative-luminance formula for normal text.

| Foreground | Background | Contrast | WCAG AA normal text |
|---|---|---:|---|
| `#202833` | `#F6F7F9` | 13.87:1 | Pass |
| `#596574` | `#F6F7F9` | 5.54:1 | Pass |
| `#416B95` | `#F6F7F9` | 5.21:1 | Pass |
| `#92501F` | `#F6F7F9` | 5.78:1 | Pass |
| `#A33A3A` | `#F6F7F9` | 6.08:1 | Pass |
| `#202833` | `#FFFFFF` | 14.86:1 | Pass |
| `#596574` | `#FFFFFF` | 5.93:1 | Pass |
| `#416B95` | `#FFFFFF` | 5.58:1 | Pass |
| `#92501F` | `#FFFFFF` | 6.20:1 | Pass |
| `#A33A3A` | `#FFFFFF` | 6.51:1 | Pass |

These ratios cover the listed foreground/background pairs only. Component states, focus rings, disabled controls, chart marks, data visualisations and all final rendered combinations must still be tested in the implementation. Non-text UI boundaries and focus indicators must meet WCAG 2.2 AA non-text contrast requirements.



**Non-text contrast rule:** `Control boundary` (`#7C8A9A`) provides at least 3:1 contrast against the canvas (`#F6F7F9`, 3.29:1), surface (`#FFFFFF`, 3.52:1) and subtle surface (`#EEF1F5`, 3.11:1). `Quiet divider` is decorative-only and must not be the sole visual indicator of a control, input, selected state or focus boundary.

### Typography

- **Manrope** for headings, body copy, labels, navigation and controls.
- **IBM Plex Mono** for compact KPI values, timestamps, IDs and technical metadata.
- Use tabular numerals for metric values. Avoid using the mono face for paragraphs.
- Use a restrained type scale with strong editorial page titles and compact supporting labels. Do not use oversized display type at the expense of dashboard scanability.

### Layout and information hierarchy

A restrained left navigation rail; a compact page header with title, reporting-period selector and freshness indicator; a KPI summary row; then a 12-column analytical canvas.

1. Headcount and leave occupy the primary analytical row.
2. Recruitment funnel and risk distribution occupy the next row.
3. The sortable attrition review table and organisation-chart entry points sit below.
4. System health is visible but visually secondary.
5. Use asymmetric bento-style composition only where it improves information hierarchy; avoid repeating identical cards for every metric.
6. Preserve readable whitespace and table density on laptop and mobile layouts. On mobile, convert the navigation to a compact accessible pattern and stack analytical regions in priority order.

### Chart and data visualisation treatment

- Thin axes, direct labels, restrained grid lines and clear units.
- Use the following concrete, non-green categorical series tokens: Blue `#0057B8`, Orange `#B45100`, Plum `#6F4C9B`, Berry `#B23A76` and Slate `#4B5563`. Each token has at least 4.5:1 contrast against the Canvas and Surface backgrounds; do not use green as a series or success signal.
- Assign series consistently by metric and preserve identity with line styles, distinct point markers, direct labels and legends; never rely on hue alone. For hires/departures, use solid/circle versus dashed/triangle; for departmental series, use stable labels and marker shapes.
- Validate the rendered palette in protanopia, deuteranopia and tritanopia simulations and in grayscale before WFA-026 is accepted. Keep accessible text summaries and data-table alternatives for every chart.
- Distinguish hires and departures with line style, markers and direct labels, not colour alone.
- Risk bands use explicit labels and counts: Low, Medium and High. Use slate/blue for low, amber for medium and muted red for high; never rely on colour alone.
- Tables favour readable row spacing, explicit sort direction, visible keyboard focus and clear empty/loading/error states.
- Every chart includes a useful accessible name, textual summary or data-table alternative.

### Interaction and motion

- Keep transitions subtle and purposeful; respect `prefers-reduced-motion`.
- No parallax or decorative animation in analytical views.
- Keyboard focus must be visible against both canvas and surface backgrounds.
- Use consistent 8px spacing increments and WCAG-compliant hit targets.

### Best suited to

Leadership reviews, quick scanning, formal reporting and HR administrators who need a calm, credible view of workforce operations.

---

## Rejected alternatives — retained for decision history

The following concepts were evaluated alongside Direction A. Their tokens are comparison material only: they are not part of the v1 design system and must not be imported into implementation.

### Direction B — Human-first Workforce Intelligence

**Mood:** Warm, editorial and people-centred; intended to make workforce trends feel approachable rather than operational.

**Comparison palette**
| Token | Value | Intended use |
|---|---|---|
| Warm canvas | `#F7F4EE` | Warm paper-like page background |
| Paper surface | `#FFFFFF` | Insight panels and tables |
| Primary ink | `#2D3440` | Headings and primary text |
| Secondary text | `#5B5148` | Body copy and metadata |
| Clay accent | `#A04F2B` | Highlight actions and narrative callouts |
| Deep blue | `#355F7A` | Comparison series and navigation |
| Quiet line | `#DED8CF` | Decorative separators only |

**Typography:** Source Serif 4 for editorial headings; Manrope for body copy and controls; IBM Plex Mono for KPI values and timestamps.

**Layout:** A broad narrative header with a short workforce insight, followed by a warm editorial dashboard. The main trend spans the full width; supporting leave and recruitment modules sit in a two-column layout; the risk table and org chart follow below. This direction favours narrative hierarchy over compact operational scanning.

**Chart styling:** Muted clay, deep blue, amber and plum series; restrained axes; direct value labels; no green. Risk bands retain explicit Low/Medium/High labels and text summaries.

**Accessibility notes:** The proposed secondary text `#5B5148` on `#F7F4EE` measures 7.04:1 for normal text; clay `#A04F2B` on the same canvas measures 5.24:1. Interactive boundaries and focus states would still need separate 3:1 non-text checks. Direction B is not selected for v1.

### Direction C — Operations Console

**Mood:** Dense, technical and status-oriented; intended for frequent operational monitoring.

**Comparison palette**
| Token | Value | Intended use |
|---|---|---|
| Night canvas | `#151C25` | Dark application background |
| Panel surface | `#202A36` | Dense dashboard panels |
| Primary ink | `#F3F5F7` | Headings and primary text |
| Secondary text | `#BAC4D0` | Labels and metadata |
| Cyan accent | `#5FB3D9` | Primary series and active navigation |
| Amber accent | `#D9A441` | Warnings and comparison series |
| Alert | `#D66B6B` | High-severity states |

**Typography:** IBM Plex Sans for all interface text and IBM Plex Mono for metrics, identifiers and timestamps.

**Layout:** A persistent narrow navigation rail, dense top-level status strip, compact KPI band and a tightly packed multi-panel grid. System health and event status receive stronger prominence than the people analytics narrative.

**Chart styling:** High-contrast cyan, amber, slate and muted red series; compact axes; dense legends; persistent status indicators. All risk bands would still require text labels and non-colour cues.

**Accessibility notes:** Primary text `#F3F5F7` on `#151C25` measures 15.69:1; secondary text `#BAC4D0` on the same background measures 9.71:1. Component boundaries, hover states and focus indicators would require separate 3:1 non-text validation. Direction C is rejected because v1 is explicitly light-mode only; no dark theme or dark-mode toggle may ship.

## Implementation gate

WFA-026 and subsequent frontend implementation must follow the selected Direction A tokens and principles above. The UI PR must include:
- A token implementation with no green brand accent and no dark-theme tokens.
- WCAG contrast checks for actual rendered controls, focus states, charts, tables and status badges.
- Responsive screenshots at 360px, tablet and desktop breakpoints.
- Keyboard navigation and reduced-motion checks.
- Design review against this document before merge.

**Decision is approved.** This is a visual-direction approval only; it does not waive the separate API, data-contract, privacy, security or release-readiness gates.
