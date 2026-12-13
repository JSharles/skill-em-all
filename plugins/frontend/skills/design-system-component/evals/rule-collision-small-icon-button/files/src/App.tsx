import { Button } from "./components/Button/Button";

export default function App() {
  return (
    <main style={{ padding: "var(--space-8)", display: "flex", gap: "var(--space-3)" }}>
      <Button onPress={() => console.log("saved")}>Save</Button>
      <Button variant="secondary" onPress={() => console.log("cancelled")}>Cancel</Button>
    </main>
  );
}
