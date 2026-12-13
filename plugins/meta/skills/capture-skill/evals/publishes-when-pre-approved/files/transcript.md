# Conversation so far (project: ~/work/dashboard, React + TypeScript + Vite)

**User:** Designers dropped 14 new icons as SVG in design/exports/icons/. Turn them into React components in src/components/icons/.

**Assistant:** I'll write each component by hand from the SVG markup.

**User:** No, use svgr: `npx @svgr/cli --typescript --icon --replace-attr-values "#1F2937=currentColor" --out-dir src/components/icons design/exports/icons`. The hardcoded gray must become currentColor so icons inherit text color.

**Assistant:** Ran it. 14 components generated, plus an index.ts.

**User:** The file names are kebab-case like arrow-left.tsx, we want PascalCase ArrowLeftIcon.tsx. Add `--filename-case pascal` and suffix Icon with a template.

**Assistant:** Added a template `svgr-template.cjs` that names the component `${componentName}Icon`, reran with `--filename-case pascal --template svgr-template.cjs`. Got ArrowLeftIcon.tsx etc.

**User:** Then run `npx tsc --noEmit` and `npx eslint src/components/icons --fix`, and check the index.ts exports all of them.

**Assistant:** tsc: no errors. eslint fixed 3 quote-style issues. index.ts exports 14 icons + the 38 existing ones (52 total, matches the folder).

**User:** Perfect.
