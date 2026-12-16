import { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import "./style.css";

/** Request current readiness on mount or refresh. Ignore stale responses after cleanup. */
function Dashboard() {
  const [attempt, refresh] = useState(0);
  const [message, setMessage] = useState("Checking connection…");
  useEffect(() => {
    const controller = new AbortController();
    setMessage("Checking connection…");
    async function check() {
      try {
        const response = await fetch("/api/health", { signal: controller.signal });
        if (!response.ok) throw new Error();
        const data = await response.json();
        if (data.status !== "ready" || !Number.isInteger(data.schema_version)) throw new Error();
        setMessage(`Ready · SQLite schema ${data.schema_version}`);
      } catch {
        if (!controller.signal.aborted) setMessage("Service unavailable");
      }
    }
    void check();
    return () => controller.abort();
  }, [attempt]);
  return <><header>Adaptive cyber deception research</header><h1>Sisyphus Lab</h1>
    <section><h2>Local service</h2><p role="status">{message}</p>
    <button onClick={() => refresh(n => n + 1)}>Check connection</button></section></>;
}

createRoot(document.getElementById("root")!).render(<Dashboard />);
