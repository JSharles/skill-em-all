# design-system-setup

Set up a design system in a React + TypeScript + Vite project, or change its theme later. You give a brand color, a font and a corner radius; you get tokens, CSS variables, base styles, Storybook with tests and accessibility checks, a reference Button, and the rules every later session follows.

## When it triggers

- "set up a design system for this project"
- "initialise un design system avec #4f46e5, Inter et un radius de 12px"
- "create design tokens and Storybook for my components"
- "change the brand color to teal" / "passe le radius à 8px" (in a project it set up)

## What it does

1. **Looks at the project** (Node version, Vite, existing Storybook, styles, CLAUDE.md) and notes what would be overwritten.
2. **Agrees on the inputs** (brand color, font, radius, and which base components to create from a checklist) and shows the plan before changing anything.
3. **Installs the stack:** `react-aria-components`, Storybook 11 with docs, the Vitest addon (stories run as tests in Chromium) and the a11y addon.
4. **Generates the tokens** with `scripts/tokens.ts`: a W3C `tokens/design.tokens.json` (palettes in OKLCH, semantic colors for light and dark, type scale, spacing, radius, target sizes, motion), picking palette steps so every pair passes WCAG AA, then `src/styles/tokens.css`, then a contrast check.
5. **Copies the assets:** `base.css` (fluid root size in %, focus ring, reduced motion), the Storybook preview (a11y tests set to fail, theme toolbar), Foundations pages that render the tokens, and a reference `Button` with 13 stories.
6. **Installs the rules** in `docs/design-system-rules.md` and imports them from `CLAUDE.md` (and points to them from `AGENTS.md`).
7. **Builds the base kit** you ticked (by default TextField, Checkbox, Switch, Select, Dialog, Card), one component at a time through `design-system-component`, each with its stories and tests.
8. **Verifies** (token check, type check, story tests, Storybook build) and reports.

To retheme, it edits the token file (or regenerates it for a new brand color), rebuilds, rechecks contrast and reruns the story tests.

## Requirements

| Requirement | Why |
| --- | --- |
| Node 22.18+ | `tokens.ts` runs as TypeScript with no build step and no dependencies. Storybook 11 needs 22.12+. |
| A Vite project (or none yet) | Storybook's Vitest addon needs Vite. |
| `design-system-component` skill | Builds the base kit (same plugin). |
| Network access to npm and Playwright's CDN | Installs packages and the Chromium used by story tests. |

No environment variables.

## Files

- `SKILL.md`: instructions for the agent.
- `scripts/tokens.ts`: `init`, `build`, `check` (run `node scripts/tokens.ts --help`). Copied into each project so it can rebuild and check its own tokens.
- `references/stack-setup.md`: install commands, files to copy, package.json scripts, verification.
- `references/tokens-and-theming.md`: token file structure, semantic colors, themes, how to change things.
- `references/base-kit.md`: the components offered at setup, their React Aria base and expected stories.
- `assets/design-system-rules.md`: the rules file installed in each project, with sources.
- `assets/styles/base.css`, `assets/storybook/*`, `assets/components/Button/*`: files copied into the project.

## Created in the project

`tokens/design.tokens.json`, `src/styles/{tokens,base}.css`, `scripts/tokens.ts`, `.storybook/preview.tsx`, `src/docs/`, `src/components/Button/` and the base kit components, `docs/design-system-rules.md`, scripts `tokens:build`, `tokens:check`, `test:stories`, and a section in `CLAUDE.md`. Nothing to clean up afterwards.
