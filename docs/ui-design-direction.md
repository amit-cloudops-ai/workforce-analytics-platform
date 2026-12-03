# WFA-007 — Workforce dashboard visual direction

**Status:** Awaiting project-lead selection  
**Audience:** HR Admin and Leadership  
**Product goal:** Turn workforce data into a clear, trusted operational picture. The dashboard should feel calm, credible and easy to scan—not like a generic admin template or an infrastructure monitoring console.

This proposal defines three distinct visual systems. It is a direction proposal, not approval to build the production UI. WFA-026 and later frontend implementation must wait until the project lead selects one direction.

## Shared experience principles

- Prioritise workforce context and decision clarity over decorative charts.
- Put the reporting period, data freshness and any limitations close to the relevant insight.
- Use a consistent 8px spacing scale, clear hierarchy and generous breathing room.
- Use one primary action per view; avoid competing calls to action.
- Design for 360px mobile width as well as desktop.
- Meet WCAG 2.2 AA contrast and keyboard requirements.
- Never use colour as the only signal: pair risk bands and chart series with labels, legends, patterns or direct values.
- Keep attrition language neutral and explanatory. A heuristic score is a review signal, not a prediction or employment decision.
- Use real product data shapes and realistic empty/loading/error states. No lorem ipsum or fabricated production claims.

---

## Direction A — Executive Signal

**Mood:** Precise, composed and boardroom-ready.

### Palette
- Canvas: #F4F5F1 (soft mineral)
- Surface: #FFFFFF
- Primary ink: #18231F
- Secondary text: #64716A
- Primary accent: #176B52 (deep green)
- Secondary accent: #B47A35 (muted amber)
- Alert: #A84E4E (muted red)

### Typography
- **Manrope** for headings, body and controls.
- **IBM Plex Mono** for compact metric values, timestamps and technical metadata.

### Layout sketch
A restrained left navigation rail; a compact page header with title, period selector and freshness indicator; a single row of workforce KPIs; then a 12-column analytical canvas. Headcount and leave occupy the primary row, recruitment and risk distribution the next row, and the sortable attrition table and org-chart entry points sit below. System health is visible but visually secondary.

### Chart treatment
Thin axes, direct labels, muted grid lines and a consistent department palette. Use a distinct shape or line pattern for hires and departures. Risk categories always include text labels and counts.

### Best suited to
Leadership reviews, quick scanning and formal reporting.

---

## Direction B — Human-first Workforce Intelligence

**Mood:** Warm, considered and people-centred without becoming informal.

### Palette
- Canvas: #F5F1E9 (warm paper)
- Surface: #FFFEFB
- Primary ink: #202A25
- Secondary text: #6D756E
- Primary accent: #285B46 (forest)
- Secondary accent: #B96E52 (clay)
- Supporting accent: #A58A4A (olive gold)
- Cool data accent: #587A86 (slate teal)

### Typography
- **Newsreader** for editorial page titles and section headings.
- **Manrope** for body text, labels, controls and numeric values.

### Layout sketch
A quiet top navigation with a clear page title and period context. The overview opens with a concise workforce summary, followed by a large headcount trend and a department comparison. Supporting insights are grouped into compact, asymmetric panels rather than identical cards. Attrition is presented as a review queue with clear explanations; the organisation chart gets a spacious, dedicated view. A small freshness line appears beside the title, while system health lives in a secondary status area.

### Chart treatment
Warm neutral chart surfaces, restrained axes and a limited set of semantic accents. Department comparisons use consistent hues; positive/negative movement is reinforced with text and symbols. Risk uses labelled bands, not red/green alone. Tables favour readable row spacing and clear sorting states.

### Best suited to
HR teams and leadership who need to interpret sensitive people data with context and care.

---

## Direction C — Operations Console

**Mood:** Focused, high-density and analytical.

### Palette
- Canvas: #151C1A (graphite)
- Surface: #202A26
- Primary text: #F1F4EF
- Secondary text: #A4B0A8
- Primary accent: #56B99A (mint)
- Secondary accent: #D5A65B (amber)
- Alert: #D77C70 (coral)

### Typography
- **Space Grotesk** for headings and navigation.
- **IBM Plex Mono** for metric values, timestamps and table metadata.

### Layout sketch
A compact persistent sidebar, dense top KPI strip and a multi-panel dashboard with high information density. Filters remain visible near each chart. The health panel is more prominent and the attrition table is designed for rapid scanning. A light-mode alternative would be required if selected for users who prefer lower visual density.

### Chart treatment
High-contrast lines and bars on dark surfaces, subtle grid lines, direct values and strong focus states. Risk bands use labels and icons in addition to colour.

### Best suited to
Frequent operational monitoring by HR analysts who work in the dashboard for extended periods.

---

## Comparison

| Criterion | A — Executive Signal | B — Human-first | C — Operations Console |
|---|---|---|---|
| Primary strength | Fast executive scanning | Trust and people context | High information density |
| Visual character | Crisp and neutral | Warm and editorial | Dark and technical |
| HR suitability | High | Very high | Medium |
| Leadership suitability | Very high | High | Medium |
| Data density | Medium-high | Medium | High |
| Recommended use | Formal review dashboard | Default workforce product | Optional future power-user mode |

## Recommendation

**Recommend Direction B — Human-first Workforce Intelligence.** Workforce analytics deals with sensitive employee information. A calm, legible and people-centred interface communicates that the platform is an analytical aid rather than a surveillance console. Its warm neutral foundation also gives charts and risk states enough contrast without making every metric look urgent.

Direction A is the strongest alternative if the product is primarily intended for board-level reporting. Direction C should only be selected if the team explicitly prioritises high-density daily monitoring over a calmer HR experience.

## Approval record

- [ ] Direction A — Executive Signal
- [ ] Direction B — Human-first Workforce Intelligence
- [ ] Direction C — Operations Console
- **Approved by:** pending
- **Approval date:** pending

After selection, lock the chosen palette, typography and layout principles here before WFA-026 begins. Contrast ratios and chart colour combinations must be measured during implementation; the hex values above are proposed tokens, not yet certified WCAG pairs.
