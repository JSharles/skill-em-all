# Base kit

Components the setup offers to create right after the reference `Button`. The user picks; each picked component is then built with the `design-system-component` skill, exactly as if the user had asked for it, so the kit follows the same rules and checklist as every later component.

Show the list as a checklist with the recommended default ticked (✓). If the user approved the plan upfront without choosing, build the default selection.

| Component | Default | React Aria base | Stories to expect |
| --- | --- | --- | --- |
| TextField | ✓ | `TextField`, `Label`, `Input`, `Text slot="description"`, `FieldError` | default, with description, required, invalid with error, disabled |
| Checkbox | ✓ | `Checkbox` (and `CheckboxGroup`) | unchecked, checked, indeterminate, disabled, invalid, group |
| Switch | ✓ | `Switch` | off, on, disabled, sizes, long label |
| Select | ✓ | `Select`, `Button`, `SelectValue`, `Popover`, `ListBox`, `ListBoxItem` | placeholder, selected, disabled option, invalid, keyboard selection |
| Dialog | ✓ | `DialogTrigger`, `Modal`, `Dialog`, `Heading` | open with button, close with Escape, focus returns to trigger, alert dialog variant |
| Card | ✓ | none (`<section>` / `<article>`) | default, with header and actions, nested radius (rule V1) |
| TextArea |   | `TextField` + `TextArea` | default, invalid, long content |
| RadioGroup |   | `RadioGroup`, `Radio` | default, selected, disabled, keyboard arrows |
| ComboBox |   | `ComboBox`, `Input`, `Popover`, `ListBox` | typing filters, no results, keyboard selection |
| Menu |   | `MenuTrigger`, `Menu`, `MenuItem`, `Popover` | open, keyboard navigation, disabled item, separator |
| Tabs |   | `Tabs`, `TabList`, `Tab`, `TabPanel` | default, keyboard arrows, disabled tab |
| Tooltip |   | `TooltipTrigger`, `Tooltip` | on hover, on focus, placement |
| Link |   | `Link` | inline, standalone, external |
| Badge |   | none (`<span>`) | each semantic color with icon or text (rule A2) |

Build them one at a time, running each component's story tests before starting the next, so a problem shows up where it comes from. Report the kit at the end as a short table: component, number of stories, tests passing.

Behavior components that belong to the future UX skill (Toast, confirmation flows) are not in the kit.
