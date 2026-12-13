---
name: design-system-setup
description: Set up a design system in a React + TypeScript + Vite project, or change its theme later. Generates W3C design tokens from a brand color, font and corner radius (with WCAG contrast checks in light and dark), CSS custom properties, CSS Modules base styles, React Aria Components, Storybook with stories run as Vitest tests and accessibility checks, a reference Button, an optional base kit of components (text field, checkbox, select, dialog...), and the project's UI rules file for CLAUDE.md. Use when the user wants to create, initialize, bootstrap or scaffold a design system, a UI kit, a component library or design tokens; set up Storybook for components; or change the brand color, palette, font, radius, dark mode or theme of an existing design system, even if they don't say "design system".
---

# design-system-setup

Install a design system in a project, or retheme one this skill installed. The result: tokens in a W3C JSON file, generated CSS variables, base styles, Storybook whose stories are tests with accessibility checks, a reference `Button`, the base components the user picks, and a rules file every later session follows. Adding or changing components afterwards is the job of the `design-system-component` skill.

The choices behind it (stack, thresholds, rules) were made by the owner of this skill; apply them, don't renegotiate them. If the project cannot follow them (Webpack, Tailwind already everywhere), say so and ask before going on.

## Stack

React + TypeScript + Vite · CSS Modules + CSS custom properties (no Tailwind, no CSS-in-JS) · React Aria Components for behavior · Storybook 11 with the Vitest addon (stories run as tests in Chromium) and the a11y addon · tokens in `tokens/design.tokens.json` (W3C format), built by `scripts/tokens.ts` (Node ≥ 22.18, no dependencies).

## Set up a design system

### 1. Look before touching

Check the Node version (`node --version`, needs 22.18+ for the token script and 22.12+ for Storybook) and what the project already has: Vite or not, an existing Storybook, `src/styles/`, `src/components/`, a CSS framework, a `CLAUDE.md` or `AGENTS.md`. Note anything that would be overwritten.

### 2. Agree on the inputs

Ask for what you don't have, offering a default for each:
- **brand color** (hex or `oklch(...)`), required;
- **font family** (default `system-ui`);
- **base corner radius** (default `0.75rem` = 12px);
- for a new project, its name and folder;
- **the base kit**: which components to create after the `Button`. Show the list from `references/base-kit.md` with its default selection ticked.

Then show the plan in a few lines (what gets installed, which files are created or replaced) and wait for the user's go-ahead. The owner wants to approve changes to their project before they happen.

### 3. Install the stack

Follow `references/stack-setup.md` sections 1 to 3 (project, `react-aria-components`, Storybook with `--features docs test a11y`).

### 4. Generate the tokens

Copy `scripts/tokens.ts` from this skill's base directory to the project's `scripts/tokens.ts`, so the project can rebuild and check its own tokens (also in CI). From the project root:

```bash
node scripts/tokens.ts init --brand '<color>' --font '<font>' --radius '<radius>'
node scripts/tokens.ts build
node scripts/tokens.ts check
```

`init` builds the palettes and picks palette steps so every text pair reaches 4.5:1 and every control border or focus ring 3:1, in both themes. It prints the steps it had to move and the primary color it kept; pass those on to the user, especially if the primary differs visibly from their brand color. `node scripts/tokens.ts --help` documents the options. For the structure of the file and later changes, read `references/tokens-and-theming.md`.

### 5. Copy the assets

Copy from this skill's `assets/` as listed in `references/stack-setup.md` section 4: `base.css`, the Storybook `preview.tsx`, the Foundations docs pages, the reference `Button`, the rules file. Add the package.json scripts (section 5) and the font package if needed (section 6).

The `Button` is the pattern every future component copies (React Aria behavior, CSS Module reading semantic tokens, `data-*` variants, stories for every state with `play` tests). Keep it as is unless the user asks otherwise.

### 6. Install the rules

Copy `assets/design-system-rules.md` to `docs/design-system-rules.md`. Then link it so every agent session applies it:
- in `CLAUDE.md` (create it if missing), add a `## Design system` section containing `@docs/design-system-rules.md` and one line saying UI work must follow it;
- if `AGENTS.md` exists, add the same pointer there (as a plain path, since other agents don't read `@` imports).

The rules live in their own file so this skill can update them later without touching the rest of `CLAUDE.md`.

### 7. Build the base kit

With the rules in place (the component skill reads them), for each component the user picked, follow the `design-system-component` skill (add a component), one at a time, running its story tests before the next. `references/base-kit.md` lists the React Aria base and the stories expected for each. The API was approved with the plan, so don't stop to re-approve each component. If `design-system-component` is not available in the session, tell the user and skip this step rather than improvising the components.

### 8. Verify

Run the checks in `references/stack-setup.md` section 7 (token check, type check, story tests, Storybook build) and fix failures before reporting. Don't weaken a check to make it pass.

### 9. Report

Tell the user, briefly: the inputs used, the primary color kept and any step the script moved, the files created or replaced, the base kit (component, stories, tests passing), how to run Storybook (`pnpm storybook`) and the tests (`pnpm test:stories`), and that new components go through `design-system-component`. Don't commit unless asked.

## Change the theme of an existing design system

When the project already has `tokens/design.tokens.json` (from this skill) and the user wants another brand color, font, radius or semantic color: read `references/tokens-and-theming.md` ("Changing things later"), make the change, then `pnpm tokens:build` and `pnpm tokens:check`, and run the story tests, since a color change can break an accessibility check. Show the diff of the token file.

## Update the rules of a project

If `docs/design-system-rules.md` in the project differs from `assets/design-system-rules.md` here, show the user the differences and replace the file only once they agree; changes they made locally may be intentional.
