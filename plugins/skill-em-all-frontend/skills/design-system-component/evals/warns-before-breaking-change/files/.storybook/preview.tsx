import { definePreview } from "@storybook/react-vite";
import addonA11y from "@storybook/addon-a11y";
import addonDocs from "@storybook/addon-docs";
import "../src/styles/tokens.css";
import "../src/styles/base.css";

export default definePreview({
  addons: [addonA11y(), addonDocs()],
  parameters: {
    // Accessibility violations fail the story test, locally and in CI.
    // A story may use "todo" only as a named, commented exception.
    a11y: { test: "error" },
    layout: "centered",
  },
  globalTypes: {
    theme: {
      description: "Color theme",
      toolbar: { title: "Theme", icon: "mirror", items: ["light", "dark"], dynamicTitle: true },
    },
  },
  initialGlobals: { theme: "light" },
  decorators: [
    (Story, { globals }) => {
      document.documentElement.dataset.theme = globals.theme;
      return <Story />;
    },
  ],
});
