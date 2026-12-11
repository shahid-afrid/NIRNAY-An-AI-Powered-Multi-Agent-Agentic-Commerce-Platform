# Design

Direction written with the Unslop method; quality floor from Impeccable and UI UX Pro Max.

- **Product**: tells Indian laptop buyers whether an exact configuration fits them, with evidence.
- **Character**: exact, candid, unhurried.
- **World**: an inspection report: spec sheets, test logs, a stamped verdict at the bottom of a
  page. It sets the cool graphite neutrals and the single ink accent.
- **Moment**: the verdict and its receipt. Elsewhere the interface stays quiet.
- **Signature**: the verdict stamp, a bordered monospace tag (`BUY`, `WAIT`, `ALTERNATIVE`,
  `AVOID`). Uppercase because a stamp is uppercase; nothing else on the page is.
- **Concept**: every recommendation reads like a signed inspection report, not an advert.

## Tokens (`frontend/src/styles/tokens.css`)

| Role | Value |
| --- | --- |
| Background / surface | `#f3f4f5` / `#ffffff` |
| Text / muted / subtle | `#14181c` / `#58616b` / `#7a838d` |
| Border | `#dde1e5` |
| Ink accent (actions, brand) | `#123c46` |
| Focus ring | `#2a5592` |
| Verdicts | BUY `#2b6e4a`, WAIT `#8a5a00`, ALTERNATIVE `#2a5592`, AVOID `#a83b37` |
| Type | IBM Plex Sans (interface), IBM Plex Mono (numbers, specs, stamps only) |
| Radius | 4px controls, 6px surfaces |
| Spacing | 4px grid: 4, 8, 12, 16, 24, 32, 48, 64 |

## Rules

- Verdict colours appear only on verdicts and their evidence, never as decoration.
- Weights 400–600; hierarchy from size and colour. No eyebrow labels, gradient text, glows,
  emoji icons or equal-card grids as page structure.
- Numbers use the mono face with tabular figures.
- Every control has hover, focus-visible, disabled and loading states; targets are at least 44px.
- Motion only where it explains a change; `prefers-reduced-motion` is respected.
- Empty states say what will appear and when; they never show a button for a feature that does
  not exist yet.
