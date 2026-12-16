# design-system-component

Add a component to a project's design system, or change an existing one, so it is built like every other: behavior from React Aria, look from semantic tokens, a story per state, tests in `play` functions, accessibility checks green.

Needs a design system installed by [`design-system-setup`](../design-system-setup/README.md).

## When it triggers

- "add a Switch component"
- "crée un composant Select avec recherche"
- "add a danger variant to the Badge"
- "the Dialog doesn't close with Escape, fix it"

## What it does

**Adding:**

1. Reads the project's `docs/design-system-rules.md` and the reference `Button`.
2. Proposes the API (name, React Aria base, props, stories) and waits for your go-ahead unless the request already spells it out.
3. Writes `src/components/<Name>/<Name>.tsx`, `.module.css` and `.stories.tsx`, using semantic tokens only.
4. Writes a story per visible state and `play` tests for pointer and keyboard use, queried by role and label.
5. Runs the component's story tests (with the a11y check) and the type check, then goes through the definition of done.

**Modifying:** reads the component, its stories and its call sites, warns before any breaking change, updates the stories and tests with the change, and reruns the tests for the component and its users.

When a request collides with a rule (a 20px button, a color outside the tokens), it explains the rule and lets you decide.

## Requirements

Node 22.18+, a project set up by `design-system-setup` (React Aria, Storybook with the Vitest and a11y addons). No environment variables.

## Files

- `SKILL.md`: instructions for the agent.
- `references/component-checklist.md`: definition of done, React Aria component map, file skeleton, styling with React Aria state attributes, props conventions.
- `references/stories-and-tests.md`: which stories to write, `play` function patterns, running the tests, when plain unit tests apply.

Nothing to clean up afterwards.
