#!/usr/bin/env node
/**
 * Design token tool for the design-system-setup skill.
 *
 * Source of truth: a W3C Design Tokens (2025.10) JSON file. This script
 *   - init  : generates that file from a brand color, a font family and a base radius,
 *             picking palette steps so every text pair passes WCAG AA contrast;
 *   - build : turns the file into a CSS file of custom properties (light + dark);
 *   - check : verifies the contrast of every surface/foreground pair in both themes.
 *
 * Zero dependencies. Needs Node >= 22.18 (runs TypeScript natively).
 * Run `node tokens.ts --help` for usage.
 */

import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { parseArgs } from "node:util";

// ---------------------------------------------------------------------------
// Color math (OKLCH <-> sRGB, WCAG 2 contrast)
// ---------------------------------------------------------------------------

type Oklch = [number, number, number]; // L 0..1, C >= 0, H degrees
type Rgb = [number, number, number]; // linear sRGB, 0..1 when in gamut

function srgbToLinear(c: number): number {
  return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
}

function linearToSrgb(c: number): number {
  return c <= 0.0031308 ? 12.92 * c : 1.055 * c ** (1 / 2.4) - 0.055;
}

function linearRgbToOklch([r, g, b]: Rgb): Oklch {
  const l = Math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b);
  const m = Math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b);
  const s = Math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b);
  const L = 0.2104542553 * l + 0.793617785 * m - 0.0040720468 * s;
  const A = 1.9779984951 * l - 2.428592205 * m + 0.4505937099 * s;
  const B = 0.0259040371 * l + 0.7827717662 * m - 0.808675766 * s;
  const C = Math.hypot(A, B);
  let H = (Math.atan2(B, A) * 180) / Math.PI;
  if (H < 0) H += 360;
  return [L, C, C < 1e-4 ? 0 : H];
}

function oklchToLinearRgb([L, C, H]: Oklch): Rgb {
  const h = (H * Math.PI) / 180;
  const A = C * Math.cos(h);
  const B = C * Math.sin(h);
  const l = (L + 0.3963377774 * A + 0.2158037573 * B) ** 3;
  const m = (L - 0.1055613458 * A - 0.0638541728 * B) ** 3;
  const s = (L - 0.0894841775 * A - 1.291485548 * B) ** 3;
  return [
    4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
    -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
    -0.0041960863 * l - 0.7034186147 * m + 1.707614701 * s,
  ];
}

function inGamut(rgb: Rgb): boolean {
  return rgb.every((c) => c >= -1e-5 && c <= 1 + 1e-5);
}

/** Lower chroma until the color fits in sRGB, keeping lightness and hue. */
function toGamut([L, C, H]: Oklch): Oklch {
  if (inGamut(oklchToLinearRgb([L, C, H]))) return [L, C, H];
  let lo = 0;
  let hi = C;
  for (let i = 0; i < 30; i++) {
    const mid = (lo + hi) / 2;
    if (inGamut(oklchToLinearRgb([L, mid, H]))) lo = mid;
    else hi = mid;
  }
  return [L, lo, H];
}

function luminance(c: Oklch): number {
  const [r, g, b] = oklchToLinearRgb(c).map((v) => Math.min(1, Math.max(0, v)));
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

function contrast(a: Oklch, b: Oklch): number {
  const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x);
  return (hi + 0.05) / (lo + 0.05);
}

function toHex(c: Oklch): string {
  return (
    "#" +
    oklchToLinearRgb(c)
      .map((v) => Math.round(Math.min(1, Math.max(0, linearToSrgb(v))) * 255))
      .map((v) => v.toString(16).padStart(2, "0"))
      .join("")
  );
}

function parseColor(input: string): Oklch {
  const s = input.trim().toLowerCase();
  const hex = s.match(/^#?([0-9a-f]{3}|[0-9a-f]{6})$/);
  if (hex) {
    let h = hex[1];
    if (h.length === 3) h = [...h].map((x) => x + x).join("");
    const rgb = [0, 2, 4].map((i) => srgbToLinear(parseInt(h.slice(i, i + 2), 16) / 255)) as Rgb;
    return linearRgbToOklch(rgb);
  }
  const ok = s.match(/^oklch\(\s*([\d.]+)(%?)\s+([\d.]+)\s+([\d.]+)(?:deg)?\s*\)$/);
  if (ok) {
    const L = Number(ok[1]) / (ok[2] ? 100 : 1);
    return [L, Number(ok[3]), Number(ok[4])];
  }
  fail(`Cannot read color "${input}". Use a hex value (#3b82f6) or oklch(0.62 0.19 259).`);
}

const round = (n: number, d = 4) => Number(n.toFixed(d));

// ---------------------------------------------------------------------------
// Palette generation
// ---------------------------------------------------------------------------

const STEPS = ["50", "100", "200", "300", "400", "500", "600", "700", "800", "900", "950"];
const LIGHTNESS: Record<string, number> = {
  "50": 0.975, "100": 0.945, "200": 0.89, "300": 0.81, "400": 0.71, "500": 0.62,
  "600": 0.54, "700": 0.47, "800": 0.39, "900": 0.32, "950": 0.25,
};
const CHROMA_CURVE: Record<string, number> = {
  "50": 0.12, "100": 0.25, "200": 0.45, "300": 0.7, "400": 0.9, "500": 1,
  "600": 1, "700": 0.9, "800": 0.75, "900": 0.6, "950": 0.5,
};
const NEUTRAL_STEPS: Record<string, number> = {
  "0": 1, "50": 0.985, "100": 0.965, "200": 0.925, "300": 0.87, "400": 0.71, "500": 0.56,
  "600": 0.45, "700": 0.37, "800": 0.28, "900": 0.21, "950": 0.17, "1000": 0.13,
};

function scale(hue: number, chroma: number): Record<string, Oklch> {
  const out: Record<string, Oklch> = {};
  for (const step of STEPS) out[step] = toGamut([LIGHTNESS[step], chroma * CHROMA_CURVE[step], hue]);
  return out;
}

/** Near-gray scale tinted with the brand hue (pure gray when the brand itself is gray). */
function neutralScale(hue: number, tint: number): Record<string, Oklch> {
  const out: Record<string, Oklch> = {};
  for (const [step, L] of Object.entries(NEUTRAL_STEPS)) {
    const C = step === "0" ? 0 : tint;
    out[step] = toGamut([L, C, hue]);
  }
  return out;
}

// ---------------------------------------------------------------------------
// Semantic tokens and contrast pairs
// ---------------------------------------------------------------------------

type Theme = "light" | "dark";

/** Preferred palette step for every semantic token, per theme. */
const SEMANTIC: Record<Theme, Record<string, string>> = {
  light: {
    background: "neutral.50", foreground: "neutral.950",
    surface: "neutral.0", "surface-foreground": "neutral.950",
    muted: "neutral.100", "muted-foreground": "neutral.600",
    primary: "brand.600", "primary-foreground": "neutral.0",
    secondary: "neutral.100", "secondary-foreground": "neutral.900",
    danger: "red.600", "danger-foreground": "neutral.0",
    success: "green.700", "success-foreground": "neutral.0",
    warning: "amber.400", "warning-foreground": "neutral.1000",
    border: "neutral.200", "input-border": "neutral.500", "focus-ring": "brand.600",
  },
  dark: {
    background: "neutral.950", foreground: "neutral.50",
    surface: "neutral.900", "surface-foreground": "neutral.50",
    muted: "neutral.800", "muted-foreground": "neutral.400",
    primary: "brand.400", "primary-foreground": "neutral.1000",
    secondary: "neutral.800", "secondary-foreground": "neutral.50",
    danger: "red.400", "danger-foreground": "neutral.1000",
    success: "green.400", "success-foreground": "neutral.1000",
    warning: "amber.400", "warning-foreground": "neutral.1000",
    border: "neutral.800", "input-border": "neutral.500", "focus-ring": "brand.400",
  },
};

/**
 * Pairs whose contrast is checked. `adjust` is the token init may move along its
 * scale to reach the minimum. 4.5 = WCAG 1.4.3 body text, 3 = WCAG 1.4.11 controls.
 */
const PAIRS: { fg: string; bg: string; min: number; adjust: string; kind: string }[] = [
  { fg: "foreground", bg: "background", min: 4.5, adjust: "foreground", kind: "text" },
  { fg: "surface-foreground", bg: "surface", min: 4.5, adjust: "surface-foreground", kind: "text" },
  { fg: "muted-foreground", bg: "background", min: 4.5, adjust: "muted-foreground", kind: "text" },
  { fg: "muted-foreground", bg: "muted", min: 4.5, adjust: "muted-foreground", kind: "text" },
  { fg: "primary-foreground", bg: "primary", min: 4.5, adjust: "primary", kind: "text" },
  { fg: "secondary-foreground", bg: "secondary", min: 4.5, adjust: "secondary-foreground", kind: "text" },
  { fg: "danger-foreground", bg: "danger", min: 4.5, adjust: "danger", kind: "text" },
  { fg: "success-foreground", bg: "success", min: 4.5, adjust: "success", kind: "text" },
  { fg: "warning-foreground", bg: "warning", min: 4.5, adjust: "warning", kind: "text" },
  { fg: "input-border", bg: "background", min: 3, adjust: "input-border", kind: "control" },
  { fg: "input-border", bg: "surface", min: 3, adjust: "input-border", kind: "control" },
  { fg: "focus-ring", bg: "background", min: 3, adjust: "focus-ring", kind: "control" },
  { fg: "focus-ring", bg: "surface", min: 3, adjust: "focus-ring", kind: "control" },
];

// ---------------------------------------------------------------------------
// Token file helpers
// ---------------------------------------------------------------------------

type Json = any;
const EXT = "com.skill-em-all.design-system";

const colorValue = (c: Oklch) => ({
  colorSpace: "oklch",
  components: [round(c[0]), round(c[1]), round(c[2], 2)],
  hex: toHex(c),
});
const rem = (n: number) => ({ value: round(n, 4), unit: "rem" });

function palettes(doc: Json): Record<string, Record<string, Oklch>> {
  const out: Record<string, Record<string, Oklch>> = {};
  for (const [name, group] of Object.entries<Json>(doc.color ?? {})) {
    if (name.startsWith("$")) continue;
    out[name] = {};
    for (const [step, tok] of Object.entries<Json>(group)) {
      if (step.startsWith("$")) continue;
      out[name][step] = tok.$value.components as Oklch;
    }
  }
  return out;
}

/** Resolve a semantic token of a theme to its color, following one alias level. */
function resolveSemantic(doc: Json, pal: Record<string, Record<string, Oklch>>, theme: Theme, name: string): Oklch {
  const tok = doc.theme?.[theme]?.[name];
  if (!tok) fail(`theme.${theme}.${name} is missing from the token file.`);
  const v = tok.$value;
  if (typeof v === "string") {
    const m = v.match(/^\{color\.([\w-]+)\.([\w-]+)\}$/);
    if (!m || !pal[m[1]]?.[m[2]]) fail(`theme.${theme}.${name}: cannot resolve alias ${v}.`);
    return pal[m[1]][m[2]];
  }
  return v.components as Oklch;
}

// ---------------------------------------------------------------------------
// Commands
// ---------------------------------------------------------------------------

function cmdInit(opts: Json) {
  const out = resolve(opts.out ?? "tokens/design.tokens.json");
  if (existsSync(out) && !opts.force) fail(`${out} already exists. Pass --force to regenerate it (manual edits are lost).`);
  if (!opts.brand) fail("--brand is required (for example --brand '#3b82f6').");
  const brand = parseColor(opts.brand);
  const radius = parseLength(opts.radius ?? "0.75rem");
  const fonts = (opts.font ?? "system-ui").split(",").map((f: string) => f.trim()).filter(Boolean);
  const sans = [...fonts, ...["system-ui", "sans-serif"].filter((f) => !fonts.includes(f))];

  const brandScale = scale(brand[2], brand[1]);
  // Anchor: the step closest in lightness becomes the exact brand color.
  const anchor = STEPS.reduce((a, b) => (Math.abs(LIGHTNESS[b] - brand[0]) < Math.abs(LIGHTNESS[a] - brand[0]) ? b : a));
  brandScale[anchor] = toGamut(brand);
  const pal: Record<string, Record<string, Oklch>> = {
    brand: brandScale,
    neutral: neutralScale(brand[2], brand[1] < 0.02 ? 0 : 0.008),
    red: scale(25, 0.2),
    green: scale(150, 0.15),
    amber: scale(75, 0.16),
  };

  // Start from the preferred steps, then walk along the scale until each pair passes.
  const theme: Record<Theme, Record<string, string>> = {
    light: { ...SEMANTIC.light },
    dark: { ...SEMANTIC.dark },
  };
  const notes: string[] = [];

  // Light primary: the brand step closest to the brand color's own lightness that
  // stays readable with white or near-black text, so the brand is recognizable.
  const best = Object.keys(pal.brand)
    .flatMap((s) => ["neutral.0", "neutral.1000"].map((fg) => ({ s, fg })))
    .filter(({ s, fg }) => contrast(pal.brand[s], pal.neutral[fg.split(".")[1]]) >= 4.5)
    .sort((a, b) => Math.abs(pal.brand[a.s][0] - brand[0]) - Math.abs(pal.brand[b.s][0] - brand[0]))[0];
  if (best) {
    theme.light.primary = `brand.${best.s}`;
    theme.light["primary-foreground"] = best.fg;
    theme.light["focus-ring"] = `brand.${best.s}`;
  }

  for (const t of ["light", "dark"] as Theme[]) {
    for (const p of PAIRS) {
      const get = (n: string) => {
        const [g, s] = theme[t][n].split(".");
        return pal[g][s];
      };
      if (contrast(get(p.fg), get(p.bg)) >= p.min) continue;
      const [group, step] = theme[t][p.adjust].split(".");
      const steps = Object.keys(pal[group]);
      const i = steps.indexOf(step);
      const other = p.adjust === p.fg ? p.bg : p.fg;
      const candidates = steps
        .map((s, j) => ({ s, d: Math.abs(j - i) }))
        .filter(({ s }) => contrast(pal[group][s], get(other)) >= p.min)
        .sort((a, b) => a.d - b.d);
      if (candidates.length) {
        theme[t][p.adjust] = `${group}.${candidates[0].s}`;
        notes.push(`${t}: ${p.adjust} moved from ${group}.${step} to ${group}.${candidates[0].s} to reach ${p.min}:1 with ${other}.`);
      } else if (p.fg.endsWith("-foreground")) {
        // Fill too mid-tone for this foreground: switch to the opposite neutral end.
        const flipped = theme[t][p.fg] === "neutral.0" ? "neutral.1000" : "neutral.0";
        theme[t][p.fg] = flipped;
        notes.push(`${t}: ${p.fg} switched to ${flipped} to stay readable on ${p.bg}.`);
      }
    }
  }

  const doc: Json = {
    $description: "Design tokens (W3C Design Tokens Format 2025.10). Source of truth; regenerate tokens.css with `tokens.ts build`.",
    $extensions: { [EXT]: { inputs: { brand: opts.brand, font: sans, radius: opts.radius ?? "0.75rem" } } },
    color: { $type: "color" } as Json,
    theme: { light: { $type: "color" } as Json, dark: { $type: "color" } as Json },
    font: {
      family: { $type: "fontFamily", sans: { $value: sans }, mono: { $value: ["ui-monospace", "SFMono-Regular", "Menlo", "monospace"] } },
      weight: { $type: "fontWeight", regular: { $value: 400 }, medium: { $value: 500 }, semibold: { $value: 600 }, bold: { $value: 700 } },
      size: {
        $type: "dimension",
        $description: "Type scale. md (17px) is the body size, xs (12px) the smallest allowed (Apple minimum is 11px).",
        xs: { $value: rem(0.75) }, sm: { $value: rem(0.875) }, md: { $value: rem(1.0625) }, lg: { $value: rem(1.25) },
        xl: { $value: rem(1.5) }, "2xl": { $value: rem(1.875) }, "3xl": { $value: rem(2.25) }, "4xl": { $value: rem(3) },
      },
      leading: { $type: "number", tight: { $value: 1.25 }, normal: { $value: 1.5 } },
    },
    radius: {
      $type: "dimension",
      $description: `Derived from the base radius (${opts.radius ?? "0.75rem"}). Nested corners: inner = outer - padding - border.`,
      sm: { $value: rem(radius * 0.5) }, md: { $value: rem(radius) }, lg: { $value: rem(radius * 1.5) },
      xl: { $value: rem(radius * 2) }, full: { $value: rem(624.9375) },
    },
    space: { $type: "dimension", $description: "4px grid." } as Json,
    target: {
      $type: "dimension",
      $description: "Interactive target sizes (Apple HIG): 44px default, 28px minimum.",
      min: { $value: rem(1.75) }, default: { $value: rem(2.75) },
    },
    duration: { $type: "duration", fast: { $value: { value: 120, unit: "ms" } }, normal: { $value: { value: 200, unit: "ms" } }, slow: { $value: { value: 320, unit: "ms" } } },
    easing: { $type: "cubicBezier", standard: { $value: [0.2, 0, 0, 1] }, emphasized: { $value: [0.3, 0, 0, 1] } },
  };
  for (const [name, steps] of Object.entries(pal)) {
    doc.color[name] = {};
    for (const [step, c] of Object.entries(steps)) doc.color[name][step] = { $value: colorValue(c) };
  }
  for (const t of ["light", "dark"] as Theme[]) {
    for (const [name, ref] of Object.entries(theme[t])) doc.theme[t][name] = { $value: `{color.${ref}}` };
  }
  for (const n of [0, 1, 2, 3, 4, 5, 6, 8, 10, 12, 16, 20, 24]) doc.space[String(n)] = { $value: rem(n * 0.25) };

  mkdirSync(dirname(out), { recursive: true });
  writeFileSync(out, JSON.stringify(doc, null, 2) + "\n");
  console.log(`Wrote ${out}`);
  for (const n of notes) console.log(`  adjusted: ${n}`);
  const [pg, ps] = theme.light.primary.split(".");
  console.log(`  primary (light) = ${pg}.${ps} ${toHex(pal[pg][ps])}; brand input ${opts.brand} = ${toHex(brand)}`);
  return out;
}

function parseLength(v: string): number {
  const m = String(v).trim().match(/^([\d.]+)(px|rem)?$/);
  if (!m) fail(`Cannot read length "${v}". Use rem (0.75rem) or px (12px).`);
  return m[2] === "px" ? Number(m[1]) / 16 : Number(m[1]);
}

function cssValue(type: string, v: Json): string {
  if (typeof v === "string" && v.startsWith("{")) return `var(--${v.slice(1, -1).replace(/\./g, "-")})`;
  switch (type) {
    case "color": return `oklch(${v.components[0]} ${v.components[1]} ${v.components[2]})`;
    case "dimension": case "duration": return `${v.value}${v.unit}`;
    case "fontFamily": return (Array.isArray(v) ? v : [v]).map((f: string) => (/[\s\d]/.test(f) && !f.includes("-") ? `"${f}"` : f)).join(", ");
    case "cubicBezier": return `cubic-bezier(${v.join(", ")})`;
    default: return String(v);
  }
}

/** Flatten every group except `theme` into [css-name, value] pairs. */
function flatten(node: Json, path: string[], type: string | undefined, out: [string, string][]) {
  const t = node.$type ?? type;
  if ("$value" in node) {
    out.push([cssName(path), cssValue(t, node.$value)]);
    return;
  }
  for (const [k, child] of Object.entries<Json>(node)) {
    if (k.startsWith("$")) continue;
    flatten(child, [...path, k], t, out);
  }
}

function cssName(path: string[]): string {
  const [head, ...rest] = path;
  const prefix: Record<string, string> = { font: "font", radius: "radius", space: "space", target: "target", duration: "duration", easing: "ease", color: "color" };
  if (head === "font") {
    const [kind, ...name] = rest;
    const map: Record<string, string> = { family: "font", weight: "font-weight", size: "text", leading: "leading" };
    return `--${map[kind] ?? kind}-${name.join("-")}`;
  }
  return `--${prefix[head] ?? head}-${rest.join("-")}`;
}

function cmdBuild(opts: Json) {
  const input = resolve(opts.in ?? "tokens/design.tokens.json");
  const out = resolve(opts.out ?? "src/styles/tokens.css");
  const doc = readJson(input);
  const base: [string, string][] = [];
  for (const [k, v] of Object.entries<Json>(doc)) {
    if (k.startsWith("$") || k === "theme") continue;
    flatten(v, [k], undefined, base);
  }
  const themeVars = (t: Theme) =>
    Object.entries<Json>(doc.theme?.[t] ?? {})
      .filter(([k]) => !k.startsWith("$"))
      .map(([k, v]) => `  --color-${k}: ${cssValue("color", v.$value)};`)
      .join("\n");
  const css = `/* Generated from ${relativeName(input)} by design-system-setup/scripts/tokens.ts. Do not edit: change the token file and run build again. */

:root {
${base.map(([n, v]) => `  ${n}: ${v};`).join("\n")}
}

:root,
[data-theme="light"] {
  color-scheme: light;
${themeVars("light")}
}

@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]) {
    color-scheme: dark;
${themeVars("dark").replace(/^/gm, "  ")}
  }
}

[data-theme="dark"] {
  color-scheme: dark;
${themeVars("dark")}
}
`;
  mkdirSync(dirname(out), { recursive: true });
  writeFileSync(out, css);
  console.log(`Wrote ${out} (${base.length} base tokens, ${Object.keys(doc.theme?.light ?? {}).filter((k) => !k.startsWith("$")).length} semantic colors per theme)`);
}

function cmdCheck(opts: Json) {
  const input = resolve(opts.in ?? "tokens/design.tokens.json");
  const doc = readJson(input);
  const pal = palettes(doc);
  let failures = 0;
  for (const t of ["light", "dark"] as Theme[]) {
    const light = Object.keys(doc.theme?.light ?? {}).filter((k) => !k.startsWith("$"));
    const here = Object.keys(doc.theme?.[t] ?? {}).filter((k) => !k.startsWith("$"));
    for (const k of light) if (!here.includes(k)) { console.log(`FAIL ${t}: semantic token "${k}" has no ${t} value`); failures++; }
    console.log(`\n${t} theme`);
    for (const p of PAIRS) {
      if (!doc.theme?.[t]?.[p.fg] || !doc.theme?.[t]?.[p.bg]) continue;
      const r = contrast(resolveSemantic(doc, pal, t, p.fg), resolveSemantic(doc, pal, t, p.bg));
      const ok = r >= p.min;
      if (!ok) failures++;
      console.log(`  ${ok ? "ok  " : "FAIL"} ${p.fg} on ${p.bg}: ${r.toFixed(2)}:1 (${p.kind}, needs ${p.min}:1)`);
    }
  }
  if (failures) {
    console.log(`\n${failures} problem(s). Move the failing token to a darker or lighter palette step in ${relativeName(input)}, then run check again.`);
    process.exit(1);
  }
  console.log("\nAll pairs pass WCAG AA in both themes.");
}

function readJson(path: string): Json {
  if (!existsSync(path)) fail(`${path} does not exist. Run \`init\` first or pass --in.`);
  try {
    return JSON.parse(readFileSync(path, "utf8"));
  } catch (e) {
    fail(`${path} is not valid JSON: ${(e as Error).message}`);
  }
}

function relativeName(p: string): string {
  return p.startsWith(process.cwd()) ? p.slice(process.cwd().length + 1) : p;
}

function fail(msg: string): never {
  console.error(`error: ${msg}`);
  process.exit(2);
}

// ---------------------------------------------------------------------------
// CLI
// ---------------------------------------------------------------------------

const HELP = `Usage: node tokens.ts <command> [options]

Commands
  init    Create the token file from a brand color, font and radius.
            --brand <color>   required, hex (#3b82f6) or oklch(0.62 0.19 259)
            --font <list>     font family list, comma separated (default: system-ui)
            --radius <len>    base corner radius, rem or px (default: 0.75rem)
            --out <path>      default: tokens/design.tokens.json
            --force           overwrite an existing file (manual edits are lost)
  build   Generate the CSS custom properties from the token file.
            --in <path>       default: tokens/design.tokens.json
            --out <path>      default: src/styles/tokens.css
  check   Check WCAG AA contrast of every semantic pair, light and dark.
            --in <path>       default: tokens/design.tokens.json
            Exit code 1 when a pair fails.

Paths are relative to the current directory (run it from the project root).
Requires Node >= 22.18. No dependencies.

Example
  node tokens.ts init --brand '#4f46e5' --font 'Inter' --radius 12px
  node tokens.ts build && node tokens.ts check
`;

const { values, positionals } = parseArgs({
  allowPositionals: true,
  options: {
    brand: { type: "string" }, font: { type: "string" }, radius: { type: "string" },
    in: { type: "string" }, out: { type: "string" }, force: { type: "boolean" }, help: { type: "boolean", short: "h" },
  },
});

const command = positionals[0];
if (values.help || !command) {
  console.log(HELP);
  process.exit(values.help ? 0 : 2);
}
if (command === "init") cmdInit(values);
else if (command === "build") cmdBuild(values);
else if (command === "check") cmdCheck(values);
else fail(`Unknown command "${command}". Run with --help.`);
