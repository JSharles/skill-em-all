# Stories and tests

Stories are the component's documentation and its tests at once. With `@storybook/addon-vitest`, every story is a Vitest test run in a real Chromium: it fails if the story throws, if its `play` assertions fail, or if axe-core finds an accessibility violation (`a11y.test: "error"` in `.storybook/preview.ts`). Sources: [Vitest addon](https://storybook.js.org/docs/writing-tests/integrations/vitest-addon), [accessibility testing](https://storybook.js.org/docs/writing-tests/accessibility-testing).

## Which stories

One story per state a user can see, named after the state:
- default, then each `variant` and each `size` (a `Sizes` story rendering all sizes side by side is fine);
- disabled, pending/loading, invalid with its error message, empty, selected/checked/open when relevant;
- long text and a translated-length label, to prove the layout doesn't break;
- icon-only (with `aria-label`) when the component allows it.

Dark mode is covered by the theme toolbar and by `npm run tokens:check`; no duplicate dark stories.

## Meta

```tsx
import type { Meta, StoryObj } from "@storybook/react-vite";
import { expect, fn } from "storybook/test";
import { Switch } from "./Switch";

const meta = {
  title: "Components/Switch",
  component: Switch,
  tags: ["autodocs"],
  args: { children: "Wi-Fi", onChange: fn() },
  argTypes: { size: { control: "inline-radio", options: ["sm", "md"] } },
} satisfies Meta<typeof Switch>;

export default meta;
type Story = StoryObj<typeof meta>;
```

`fn()` makes handlers spy functions you can assert on; `satisfies Meta` keeps args typed.

## Play functions

Test what a user does, the way they perceive it: query by role and accessible name, then by label; `getByTestId` only as a last resort. A component that can't be found by role usually has an accessibility problem.

```tsx
export const ToggleWithPointer: Story = {
  play: async ({ args, canvas, userEvent }) => {
    const control = canvas.getByRole("switch", { name: "Wi-Fi" });
    await userEvent.click(control);
    await expect(control).toBeChecked();
    await expect(args.onChange).toHaveBeenCalledWith(true);
  },
};

export const ToggleWithKeyboard: Story = {
  play: async ({ canvas, userEvent }) => {
    await userEvent.tab();
    const control = canvas.getByRole("switch", { name: "Wi-Fi" });
    await expect(control).toHaveFocus();
    await userEvent.keyboard(" ");
    await expect(control).toBeChecked();
  },
};
```

Cover, as they apply: pointer interaction, keyboard interaction (Tab to reach, Enter/Space to act, arrows inside lists and menus, Escape to close), disabled does nothing, the error message is announced (`getByText` inside the field, or `toHaveAccessibleDescription`), minimum target size (`getBoundingClientRect()` ≥ 28px). Overlays (popover, dialog, menu) render outside the story root: query them with `within(document.body)` or `screen` from `storybook/test`.

## Running

```bash
npm run test:stories                                   # all stories
npx vitest run --project=storybook src/components/Switch   # one component
```

When the a11y check fails, read the axe rule id and fix the cause (missing name, contrast, wrong role). Setting `parameters: { a11y: { test: "todo" } }` on a story is allowed only with the user's agreement and a comment saying why and until when.

## Plain unit tests

Only for logic that isn't rendering (a formatting helper, a custom hook): `<name>.test.ts` next to it, Vitest, no DOM if possible. Anything a user sees or does is tested in a story.
