# Design system rules

These rules apply to every change to the UI of this project. They are installed by the `design-system-setup` skill; update them through that skill rather than by hand, so every project keeps the same rules. Apple's Human Interface Guidelines win wherever they do not fall below WCAG 2.2 level AA.

## How the system is built

- **Tokens are the only source of values.** Colors, sizes, spacing, radii, fonts, durations and easings come from `tokens/design.tokens.json` (W3C Design Tokens format). `src/styles/tokens.css` is generated from it with `npm run tokens:build`; never edit the CSS by hand. No hardcoded color, `px` size or duration in components.
- **Components read semantic tokens** (`--color-primary`, `--color-muted-foreground`, `--color-border`…), never palette steps (`--color-brand-600`). Every fill has a matching `-foreground` for the text and icons on it.
- **Stack:** React + TypeScript + Vite, styles in CSS Modules, behavior from React Aria Components (keyboard, focus, ARIA). Do not hand-write ARIA behavior that React Aria provides.
- **One folder per component** in `src/components/<Name>/`: `<Name>.tsx`, `<Name>.module.css`, `<Name>.stories.tsx`. Components take props and render; they fetch no data and hold no business logic. They accept `className` and forward other props and `ref`.
- **Stories are the tests.** One story per state that matters (each variant and size, disabled, pending/loading, error, empty, long text). Interactions are tested in `play` functions with role and label queries (`getByRole`, `getByLabelText`). Storybook's a11y check runs on every story with `a11y.test: "error"`; `"todo"` only as a named, commented exception.
- **Contrast is checked by script:** after any token change run `npm run tokens:check`; it must pass in light and dark.

## Accessibility

- **A1 Contrast.** Body text at least 4.5:1 against its background. Large text (24px, or 18.5px bold), icons and control borders at least 3:1. Checked in light and dark. ([WCAG 1.4.3](https://www.w3.org/TR/WCAG22/#contrast-minimum), [WCAG 1.4.11](https://www.w3.org/TR/WCAG22/#non-text-contrast)) Apple's lower threshold from 18pt is not used.
- **A2 Not color alone.** A state or category is also shown by an icon, a shape or a word. ([Apple](https://developer.apple.com/design/human-interface-guidelines/accessibility), [WCAG 1.4.1](https://www.w3.org/TR/WCAG22/#use-of-color))
- **A3 Target size.** Anything clickable is 44×44px (2.75rem, `--target-default`) by default and never under 28×28px (1.75rem, `--target-min`). The visible part can be smaller if padding or an invisible hit area makes up the size. ([Apple](https://developer.apple.com/design/human-interface-guidelines/accessibility), [WCAG 2.5.8](https://www.w3.org/WAI/standards-guidelines/wcag/new-in-22/))
- **A4 Room between controls.** About 12px (0.75rem) around bordered controls, 24px (1.5rem) around borderless ones. ([Apple](https://developer.apple.com/design/human-interface-guidelines/accessibility))
- **A5 Keyboard.** Every component works with the keyboard alone, in a logical order. React Aria handles it for its components; test it in a `play` function. ([WCAG 2.1.1](https://www.w3.org/TR/WCAG22/#keyboard), [Apple](https://developer.apple.com/design/human-interface-guidelines/accessibility))
- **A6 Visible focus.** A 2px outline in `--color-focus-ring` (3:1 against the background), shown for keyboard focus (`:focus-visible` / `[data-focus-visible]`), never hidden under a sticky header or a banner. ([WCAG 2.4.11, 2.4.13](https://www.w3.org/WAI/standards-guidelines/wcag/new-in-22/))
- **A8 Text resize.** Text can grow to 200% without breaking the layout: sizes in `rem`, no fixed heights on anything that holds text. ([Apple](https://developer.apple.com/design/human-interface-guidelines/accessibility), [WCAG 1.4.4](https://www.w3.org/TR/WCAG22/#resize-text))
- **A9 Font weight.** Thin weights only at large sizes. ([Apple](https://developer.apple.com/design/human-interface-guidelines/accessibility))
- **A10 Reduced motion.** Under `prefers-reduced-motion: reduce`, movement and zoom become fades and nothing flashes. ([Apple](https://developer.apple.com/design/human-interface-guidelines/accessibility), [WCAG 2.3.1](https://www.w3.org/TR/WCAG22/#three-flashes-or-below-threshold))
- **A11 Names and labels.** Every field component renders a visible label; every icon-only button has an `aria-label`. ([WCAG 3.3.2](https://www.w3.org/TR/WCAG22/#labels-or-instructions), [WCAG 4.1.2](https://www.w3.org/TR/WCAG22/#name-role-value))

## Visual construction (house rules)

- **V1 Concentric corners.** A nested element's radius = outer radius − padding − border (12 − 4 = 8; 12 − 1 − 9 = 2). If the result is 0 or less, never a sharp corner: use about half the outer radius. If the gap is at least twice the outer radius, the child keeps its own radius.
- **V2 One button padding model**, set in the shared Button only: vertical padding in `em` (`--py: 0.5em`), horizontal padding derived from it (`--px: calc(var(--py) + (1lh - 1cap) / 2)`), icons `1lh` high with `aspect-ratio: 1` and `margin-inline-start: calc(var(--py) - var(--px))`, a border on every variant (transparent when invisible), and a minimum height of `--target-default` (44px). No one-off height or padding classes on buttons.
- **V3 Units.** Everything in `rem`, except 1px borders and outlines, which stay in `px` so they stay sharp. The root size is set in `%` so the user's browser setting is respected, and grows gently from 1280px wide, capped at 156.25% (see `src/styles/base.css`).

## Defaults

- Body text 17px (`--text-md`), nothing under 12px (`--text-xs`). Spacing on a 4px grid (`--space-*`). Focus ring 2px with 3:1 contrast.
