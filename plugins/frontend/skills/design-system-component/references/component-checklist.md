# Component checklist

Definition of done for a component of the design system, then the patterns to build it. The project's `docs/design-system-rules.md` is the authority; this file explains how to apply it.

## Contents

1. Definition of done
2. Pick the React Aria base
3. Files and skeleton
4. Styling
5. Props API

## 1. Definition of done

- [ ] Built on the matching React Aria component when one exists (section 2); no hand-written ARIA or key handling that React Aria already provides.
- [ ] Three files in `src/components/<Name>/`: `<Name>.tsx`, `<Name>.module.css`, `<Name>.stories.tsx`. Exported from the components index if the project has one.
- [ ] Only semantic tokens in the CSS (`--color-*` roles, `--space-*`, `--radius-*`, `--text-*`, `--target-*`, `--duration-*`). No hex, no `px` except 1px borders and outlines, no palette steps like `--color-brand-600`.
- [ ] Interactive parts at least `--target-min` (28px), `--target-default` (44px) for primary actions and touch; 12px/24px room between controls.
- [ ] Visible focus via `[data-focus-visible]` (2px `--color-focus-ring`, offset 2px).
- [ ] Nested corners concentric (inner = outer − padding − border; ≤ 0 means about outer/2).
- [ ] Every field has a visible label; every icon-only control has an `aria-label`.
- [ ] Meaning never by color alone: an icon or text goes with error, success, warning.
- [ ] Movement and zoom replaced by a fade under `prefers-reduced-motion: reduce`.
- [ ] Text containers have no fixed height; long and translated text wraps or truncates on purpose.
- [ ] A story for every state that matters, `play` tests for every interaction, keyboard included (see `stories-and-tests.md`).
- [ ] `npm run test:stories` green with the a11y check at `"error"`; type check green.

## 2. Pick the React Aria base

React Aria Components (`react-aria-components`) provides unstyled, accessible building blocks. Use the closest one and style it; check the [component list](https://react-spectrum.adobe.com/react-aria/components.html) for anything not below.

| Need | React Aria Components |
| --- | --- |
| Button, icon button, toggle | `Button`, `ToggleButton`, `ToggleButtonGroup` |
| Link | `Link` |
| Text field, text area, search | `TextField` + `Label` + `Input`/`TextArea` + `Text slot="description"` + `FieldError`; `SearchField` |
| Number, date, time | `NumberField`, `DatePicker`, `DateField`, `TimeField`, `Calendar` |
| Checkbox, radio, switch | `Checkbox`, `CheckboxGroup`, `RadioGroup` + `Radio`, `Switch` |
| Select, combobox, autocomplete | `Select`, `ComboBox`, `Autocomplete` (with `ListBox`, `Popover`) |
| Menu, dropdown | `MenuTrigger` + `Menu` + `MenuItem` + `Popover` |
| Dialog, modal, alert dialog, sheet | `DialogTrigger` + `Modal` + `Dialog` (`role="alertdialog"` for confirmations) |
| Popover, tooltip | `Popover`, `TooltipTrigger` + `Tooltip` |
| Tabs | `Tabs`, `TabList`, `Tab`, `TabPanel` |
| List, table, grid | `ListBox`, `GridList`, `Table`, `Tree` |
| Slider, progress, meter | `Slider`, `ProgressBar`, `Meter` |
| Disclosure, accordion | `Disclosure`, `DisclosureGroup` |
| Toast | `UNSTABLE_Toast*` if available; otherwise ask the user before building one |

Purely visual pieces (Card, Badge, Avatar, Stack) have no React Aria base: plain elements with the right semantics (`<section>`, `<span>`, `<img alt>`).

## 3. Files and skeleton

Mirror the project's `src/components/Button/`. The usual shape:

```tsx
import type { Ref } from "react";
import { Switch as AriaSwitch, type SwitchProps as AriaSwitchProps, composeRenderProps } from "react-aria-components";
import styles from "./Switch.module.css";

export interface SwitchProps extends AriaSwitchProps {
  size?: "sm" | "md";
  ref?: Ref<HTMLLabelElement>;
}

export function Switch({ size = "md", className, children, ...props }: SwitchProps) {
  return (
    <AriaSwitch
      {...props}
      data-size={size}
      className={composeRenderProps(className, (custom) => [styles.switch, custom].filter(Boolean).join(" "))}
    >
      <span className={styles.track} aria-hidden="true"><span className={styles.thumb} /></span>
      {children}
    </AriaSwitch>
  );
}
```

- Variants and sizes as `data-variant` / `data-size` attributes, styled in the module, so stories and CSS share one vocabulary.
- `className` merged through `composeRenderProps` (it can be a function in React Aria).
- `ref` as a prop (React 19). Spread the remaining props onto the React Aria component.
- No data fetching, no global state, no business rules: the component receives everything through props.

## 4. Styling

React Aria exposes states as data attributes; style those, not `:hover` or `:focus`:

`[data-hovered]`, `[data-pressed]`, `[data-focus-visible]`, `[data-focused]`, `[data-disabled]`, `[data-selected]`, `[data-invalid]`, `[data-pending]`, `[data-open]`/`[data-expanded]`, `[data-placement]`, `[data-entering]`/`[data-exiting]` (animations).

- Hover and pressed states tint the fill with its foreground, as the Button does: `color-mix(in oklch, var(--bg), var(--fg) 8%)` (hover), `14%` (pressed).
- Disabled: `opacity: 0.45; cursor: not-allowed` (WCAG exempts disabled controls from contrast).
- Invalid: `--color-danger` border plus an icon or text in the `FieldError`, never the color alone.
- Animations use `--duration-*` and `--ease-*`; add a `@media (prefers-reduced-motion: reduce)` block that replaces transforms with opacity.
- Sizes in `rem` / `em`; heights as `min-block-size`, never `height`, on anything holding text.

## 5. Props API

Keep it small and predictable, and consistent with existing components:
- Same names everywhere: `variant`, `size`, `isDisabled`, `isInvalid`, `onPress`/`onChange` (React Aria conventions: `is*` booleans, `on*` handlers).
- Controlled and uncontrolled both work when React Aria supports it (`value`/`defaultValue`, `isSelected`/`defaultSelected`).
- Required accessible names in the type when the component can be icon-only.
- Changing an existing prop name or behavior is a breaking change: list the call sites (`grep -rn "<Name"`) and tell the user before doing it.
