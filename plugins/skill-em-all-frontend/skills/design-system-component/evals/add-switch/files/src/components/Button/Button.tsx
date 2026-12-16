import type { Ref } from "react";
import {
  Button as AriaButton,
  type ButtonProps as AriaButtonProps,
  composeRenderProps,
} from "react-aria-components";
import styles from "./Button.module.css";

export interface ButtonProps extends AriaButtonProps {
  /** Visual weight. One `primary` per screen; the rest `secondary` or `ghost`. */
  variant?: "primary" | "secondary" | "ghost" | "danger";
  /** `sm` keeps the 28px minimum target; `md` and `lg` reach 44px. */
  size?: "sm" | "md" | "lg";
  ref?: Ref<HTMLButtonElement>;
}

/**
 * Reference component of the design system: behavior from React Aria
 * (keyboard, focus, press, disabled and pending states), look from tokens only.
 * Icon-only buttons need an `aria-label`.
 */
export function Button({ variant = "primary", size = "md", className, ...props }: ButtonProps) {
  return (
    <AriaButton
      {...props}
      data-variant={variant}
      data-size={size}
      className={composeRenderProps(className, (custom) =>
        [styles.button, custom].filter(Boolean).join(" "),
      )}
    />
  );
}
