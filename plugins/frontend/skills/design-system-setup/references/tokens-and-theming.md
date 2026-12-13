# Tokens and theming

How the token file is organized, what each group means, and how to change it later. Read it before editing `tokens/design.tokens.json` or when the user asks to change a color, font, radius or theme.

## The file

`tokens/design.tokens.json` follows the [W3C Design Tokens Format Module 2025.10](https://w3c.github.io/cg-reports/design-tokens/CG-FINAL-format-20251028/): every token is an object with `$value`, and `$type` is set on its group. Aliases reference another token as `{color.brand.600}`. Being a standard, the same file can later feed iOS or Android code generators (Style Dictionary, Terrazzo) without rewriting it.

| Group | Type | CSS variables | Notes |
| --- | --- | --- | --- |
| `color.brand`, `color.neutral`, `color.red`, `color.green`, `color.amber` | color (OKLCH, with a hex fallback) | `--color-brand-600`… | Palettes, steps 50 to 950 (neutral adds 0 and 1000). Components never use them directly. The brand step closest to the brand color is the exact brand color. |
| `theme.light`, `theme.dark` | color aliases | `--color-primary`, `--color-primary-foreground`… | Semantic roles; the only colors components use. Both themes define the same names. |
| `font.family` | fontFamily | `--font-sans`, `--font-mono` | |
| `font.weight` | fontWeight | `--font-weight-medium`… | |
| `font.size` | dimension | `--text-xs` … `--text-4xl` | `md` = 17px body size (Apple default); `xs` = 12px, the smallest. |
| `font.leading` | number | `--leading-tight`, `--leading-normal` | |
| `radius` | dimension | `--radius-sm`, `--radius-md`, `--radius-lg`, `--radius-xl`, `--radius-full` | `md` is the base radius; the others are ×0.5, ×1.5, ×2. |
| `space` | dimension | `--space-0` … `--space-24` | `--space-n` = n × 4px. |
| `target` | dimension | `--target-default` (44px), `--target-min` (28px) | Minimum sizes of anything clickable. |
| `duration`, `easing` | duration, cubicBezier | `--duration-fast`, `--ease-standard`… | |

## Semantic colors

Every fill has a `-foreground` for the text and icons on it: `background`/`foreground`, `surface`/`surface-foreground` (cards, popovers), `muted`/`muted-foreground` (subdued areas and secondary text), `primary`, `secondary`, `danger`, `success`, `warning`. Plus `border` (decorative dividers, no contrast requirement), `input-border` (borders that identify a control, 3:1) and `focus-ring` (3:1).

To add a role (for example `info`), add it to both `theme.light` and `theme.dark`, rebuild, and add its pair to `PAIRS` in `scripts/tokens.ts` if it carries text, so `check` covers it.

## Themes

`tokens.css` applies the light theme by default, the dark theme when the OS prefers dark, and lets `data-theme="light"` or `data-theme="dark"` on `<html>` force either one. Only semantic tokens change between themes; palettes, sizes and spacing do not.

## Changing things later

Always end with `npm run tokens:build` then `npm run tokens:check`, and show the user what changed (`git diff tokens/`).

- **One semantic color** ("make the primary darker"): point the alias to another step in `theme.light` and/or `theme.dark`.
- **Font or radius:** edit `font.family.sans` or the `radius` values (keep the ×0.5 / ×1.5 / ×2 ratios), and update the inputs recorded in `$extensions`.
- **New brand color:** rerun `node scripts/tokens.ts init --brand <color> --font <font> --radius <radius> --force`, reusing the other inputs from `$extensions`. This regenerates the whole file, so first check with `git diff` whether the user edited it by hand, and reapply those edits after.
- **A pair fails `check`:** move the token named in the message one step darker or lighter on its palette until it passes. Never lower the thresholds: they are WCAG AA (4.5:1 for text, 3:1 for control borders and focus).
