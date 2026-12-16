# Stack setup

Commands and configuration for step 3 of the setup workflow. Versions checked in December 2026: Storybook 11 (needs Node 22.12+, Vite 5+, Vitest 3+, TypeScript 5.9+), React Aria Components 1.x.

## Contents

1. New project or existing project
2. Dependencies
3. Storybook
4. Files copied from the skill
5. package.json scripts
6. Fonts
7. Verification

## 1. New project or existing project

- **No project yet:** `pnpm create vite <name> --template react-ts --no-interactive`, then `cd <name> && pnpm install`. New projects use pnpm; if `pnpm --version` fails, enable it with `corepack enable pnpm` (or `npm install -g pnpm`).
- **Existing project:** it must build with Vite (Storybook's Vitest addon does not work with Webpack). If it uses Webpack or Next.js, stop and tell the user: the story tests need Vite. Look at what is already there (`src/styles/`, `src/components/`, an existing Storybook, Tailwind) and report conflicts before changing anything. Never delete existing styles or components; ask.

In an existing project, use the package manager it already uses (`pnpm-lock.yaml`, `package-lock.json`, `yarn.lock`, `bun.lock`) and translate the commands below, which use pnpm.

## 2. Dependencies

```bash
pnpm add react-aria-components
```

No CSS framework: styles are CSS Modules, which Vite supports out of the box (`*.module.css`). Add the CSS Modules type declaration only if `src/vite-env.d.ts` lacks `/// <reference types="vite/client" />`.

## 3. Storybook

```bash
pnpm dlx --allow-build=esbuild create-storybook@latest --features docs test a11y --package-manager=pnpm
```

`docs` gives autodocs and MDX, `test` installs `@storybook/addon-vitest` (stories run as Vitest tests in a real Chromium through Playwright; it adds a `storybook` test project to `vite.config.ts`), `a11y` installs `@storybook/addon-a11y` (axe-core on every story). `--allow-build=esbuild` pre-approves esbuild's install script, which pnpm 10+ blocks by default. Add `--yes` if it still prompts. If pnpm later warns about other ignored build scripts, approve them with `pnpm approve-builds`. If the browser download fails, run `pnpm exec playwright install chromium` afterwards. If Storybook is already installed, add what is missing instead:

```bash
pnpm exec storybook add @storybook/addon-vitest
pnpm exec storybook add @storybook/addon-a11y
```

Then delete the example stories the installer created (`src/stories/`), after checking the user did not write any of them.

**TypeScript 7.** Recent Vite templates ship TypeScript 7, whose package lacks the compiler API Storybook uses for the Controls and args tables. Storybook prints a warning and falls back to an older docgen; the tests still pass. To fix it, replace the `typescript` devDependency with `"@typescript/native": "npm:typescript@^7"` and `"typescript": "npm:@typescript/typescript6@^6"`, as the warning explains, then `pnpm install`. Mention it to the user rather than doing it silently.

## 4. Files copied from the skill

| From (skill `assets/`) | To (project) | Notes |
| --- | --- | --- |
| `styles/base.css` | `src/styles/base.css` | Import in `src/main.tsx` after `tokens.css`. |
| `storybook/preview.tsx` | `.storybook/preview.tsx` | Replaces the generated one (Storybook 11 `definePreview` format); merge back any addon or decorator the user had. Imports both CSS files, sets `a11y.test: "error"` and adds a light/dark theme toolbar. |
| `storybook/TokenDocs.tsx`, `storybook/Foundations.mdx` | `src/docs/` | Foundations pages; they import `../../tokens/design.tokens.json`. |
| `components/Button/*` | `src/components/Button/` | Reference component every later component copies. |
| `design-system-rules.md` | `docs/design-system-rules.md` | Then link it, see the SKILL.md. |
| `../scripts/tokens.ts` | `scripts/tokens.ts` | So the project builds and checks its own tokens, in CI too. |

In `src/main.tsx`:

```ts
import "./styles/tokens.css";
import "./styles/base.css";
```

Remove the Vite template's `index.css` / `App.css` imports if they set colors or fonts, after showing the user.

## 5. package.json scripts

```json
{
  "scripts": {
    "tokens:build": "node scripts/tokens.ts build",
    "tokens:check": "node scripts/tokens.ts check",
    "test:stories": "vitest run --project=storybook"
  }
}
```

Keep the scripts the installers added (`storybook`, `build-storybook`). The Storybook installer adds no test script, hence `test:stories`. If the Vitest config names the Storybook project differently, adjust `--project`. `scripts/tokens.ts` needs Node 22.18+ (native TypeScript); on an older Node, tell the user to upgrade or call it with `node --experimental-strip-types`.

## 6. Fonts

The token file only stores the family name. If the font is not a system font, install it as a package so it is self-hosted, for example `pnpm add @fontsource-variable/inter` and `import "@fontsource-variable/inter";` in `src/main.tsx`. Use the family name the package documents (`"Inter Variable"`) in the token file, then rebuild.

## 7. Verification

Run, in order, and fix before reporting done:

```bash
pnpm tokens:check
pnpm exec tsc --noEmit -p tsconfig.app.json   # or the project's own type-check command
pnpm test:stories
pnpm build-storybook
```

If `test:stories` fails on accessibility, read the axe message: it is almost always a missing label or a contrast pair. Fix the cause; do not switch the story to `"todo"` without the user's agreement.
