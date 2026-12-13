---
name: design-system-component
description: Add a new component to a project's design system, or modify an existing one (new variant, size, state, prop, style or behavior fix), following its rules - React Aria Components for behavior, CSS Modules reading semantic tokens only, a Storybook story per state with play-function tests and accessibility checks. Use whenever the user asks to create, build, add, change, restyle, extend or fix a UI component (button, input, select, dialog, menu, card, badge, tabs...) in a project that has docs/design-system-rules.md or tokens/design.tokens.json, even if they don't mention the design system or Storybook.
---

# design-system-component

Add a component to the project's design system, or change one, so that it ends up like every other component: accessible behavior from React Aria, look from semantic tokens, one story per state, tests in `play` functions, green accessibility checks.

## 0. Check the design system is there

The project must have `docs/design-system-rules.md`, `tokens/design.tokens.json` and `src/components/Button/` (installed by the `design-system-setup` skill). If they are missing, tell the user and suggest setting up the design system first rather than improvising one. If they exist but look different from what this skill expects, the project's files win.

Read `docs/design-system-rules.md` and the `Button` folder (`.tsx`, `.module.css`, `.stories.tsx`) before writing anything: they are the rules and the pattern to copy.

## Add a component

### 1. Agree on the API

From the request, work out the component's name, purpose, variants, sizes, states and props, and the React Aria component it builds on (table in `references/component-checklist.md`, section 2). If an existing component already covers most of it, propose a variant of that one instead of a near-duplicate.

Show the user a short proposal (name, React Aria base, props with types and defaults, list of stories) and wait for their go-ahead, unless the request already spells all of it out. The owner wants to decide the API of their components.

### 2. Build it

Write the three files in `src/components/<Name>/` following `references/component-checklist.md` (skeleton, styling with React Aria's `data-*` state attributes, props conventions). Use only semantic tokens; if a value you need has no token, say so and propose adding one to the token file rather than hardcoding it.

### 3. Write the stories and tests

Follow `references/stories-and-tests.md`: a story per visible state, `play` functions for pointer and keyboard interactions, queries by role and label.

### 4. Verify

Run the story tests for this component, then the type check:

```bash
pnpm exec vitest run --project=storybook src/components/<Name>
pnpm exec tsc --noEmit -p tsconfig.app.json   # or the project's type-check command
```

Fix failures at their cause. An accessibility failure is a real bug: don't switch the story to `a11y: { test: "todo" }` without the user's agreement. Go through the definition of done in `references/component-checklist.md` section 1 before reporting.

### 5. Report

List the files created, the props, the stories, and the test result, and mention anything you could not satisfy and why. Don't commit unless asked.

## Modify a component

1. Read the component, its CSS Module and its stories, and find where it is used (`grep -rn "<Name" src`).
2. Say what will change. If a prop is renamed or removed or a behavior changes, list the affected call sites and get the user's agreement first: it is a breaking change for the rest of the app.
3. Make the change following the same checklist, and update the stories: a new state gets its story, a new interaction gets a `play` test, a removed variant loses its story.
4. Verify as in step 4 above, for this component and for the components that use it.
5. Report what changed and which call sites were updated.

## When a rule can't be met

Some requests collide with the rules (a 20px icon button, a color outside the palette, a custom gesture without an alternative). Explain which rule and why it exists, propose the compliant version, and let the user decide. If they choose the exception, implement it with a comment naming the rule it bends.
