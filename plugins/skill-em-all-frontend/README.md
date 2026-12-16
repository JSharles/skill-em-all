# skill-em-all-frontend

Skills for React web projects. Enable this domain on projects with a web UI: it sets up a design system (tokens, base styles, Storybook with accessibility tests, UI rules) and keeps every component built the same way.

## Install

```bash
claude plugin marketplace add JSharles/skill-em-all   # once per machine
claude plugin install skill-em-all-frontend@skill-em-all
```

Other agents: `npx skills add JSharles/skill-em-all`.

## Skills

| Skill | What it does |
| --- | --- |
| [`design-system-setup`](skills/design-system-setup/README.md) | Sets up a design system in a React + Vite project from a brand color, font and radius: W3C tokens with contrast checks, CSS variables, React Aria, Storybook with story tests and a11y checks, a reference Button, a base kit of components you pick, and the project's UI rules. Also changes the theme later. |
| [`design-system-component`](skills/design-system-component/README.md) | Adds or modifies a component of that design system: React Aria base, CSS Module on semantic tokens, a story per state with `play` tests, green accessibility checks. |

## Shared choices

Both skills apply the same decisions, written into each project's `docs/design-system-rules.md`:

- **Stack:** React + TypeScript + Vite, CSS Modules and CSS custom properties (no Tailwind), React Aria Components, Storybook 11 with the Vitest and a11y addons.
- **Rules:** Apple's Human Interface Guidelines first, never below WCAG 2.2 AA: 4.5:1 text contrast (3:1 large text and controls), 44px targets (28px minimum), 17px body text, visible 2px focus, reduced motion, plus house rules for concentric corners, button padding and `rem` units.
- Behavior rules (toasts, confirmations, flows) are deliberately left out: they belong to a future UX skill.

## Requirements

- Node 22.18+ (the token script runs TypeScript natively, with no dependencies) and pnpm for new projects (existing projects keep their package manager).
- A Vite-based project: Storybook's Vitest addon does not work with Webpack.
- Playwright's Chromium for the story tests (the Storybook installer downloads it).
