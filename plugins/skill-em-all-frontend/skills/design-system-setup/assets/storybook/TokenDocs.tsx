/**
 * Renders the design tokens straight from the token file, for the Foundations page.
 * Values shown are the live CSS custom properties, so the page follows the theme toolbar.
 */
import tokens from "../../tokens/design.tokens.json";

type Group = Record<string, unknown>;
const keys = (g: Group | undefined) => Object.keys(g ?? {}).filter((k) => !k.startsWith("$"));
const grid = { display: "grid", gap: "var(--space-3)" } as const;

export function SemanticColors() {
  const names = keys(tokens.theme.light as Group);
  const fills = names.filter((n) => n !== "foreground" && !n.endsWith("-foreground"));
  return (
    <div style={{ ...grid, gridTemplateColumns: "repeat(auto-fill, minmax(12rem, 1fr))" }}>
      {fills.map((n) => {
        const fg = names.includes(`${n}-foreground`) ? `var(--color-${n}-foreground)` : "var(--color-foreground)";
        return (
          <div
            key={n}
            style={{
              background: `var(--color-${n})`,
              color: fg,
              border: "1px solid var(--color-border)",
              borderRadius: "var(--radius-md)",
              padding: "var(--space-4)",
            }}
          >
            <strong>{n}</strong>
            <div style={{ fontSize: "var(--text-sm)" }}>--color-{n}</div>
          </div>
        );
      })}
    </div>
  );
}

export function Palette() {
  const color = tokens.color as unknown as Record<string, Group>;
  return (
    <div style={grid}>
      {keys(color).map((name) => (
        <div key={name}>
          <div style={{ fontWeight: 600 }}>{name}</div>
          <div style={{ display: "flex" }}>
            {keys(color[name]).map((step) => (
              <div
                key={step}
                title={`--color-${name}-${step}`}
                style={{ flex: 1, blockSize: "3rem", background: `var(--color-${name}-${step})` }}
              />
            ))}
          </div>
        </div>
      ))}
    </div>
  );
}

export function TypeScale() {
  return (
    <div style={grid}>
      {keys(tokens.font.size as Group).map((s) => (
        <div key={s} style={{ fontSize: `var(--text-${s})`, lineHeight: "var(--leading-tight)" }}>
          {s}: The quick brown fox
        </div>
      ))}
    </div>
  );
}

export function Spacing() {
  return (
    <div style={grid}>
      {keys(tokens.space as Group).map((s) => (
        <div key={s} style={{ display: "flex", alignItems: "center", gap: "var(--space-3)" }}>
          <code style={{ inlineSize: "8rem" }}>--space-{s}</code>
          <div style={{ blockSize: "1rem", inlineSize: `var(--space-${s})`, background: "var(--color-primary)" }} />
        </div>
      ))}
    </div>
  );
}

export function Radii() {
  return (
    <div style={{ display: "flex", gap: "var(--space-4)", flexWrap: "wrap" }}>
      {keys(tokens.radius as Group).map((r) => (
        <div
          key={r}
          style={{
            inlineSize: "5rem",
            blockSize: "5rem",
            borderRadius: `var(--radius-${r})`,
            background: "var(--color-muted)",
            border: "1px solid var(--color-input-border)",
            display: "grid",
            placeItems: "center",
          }}
        >
          {r}
        </div>
      ))}
    </div>
  );
}
