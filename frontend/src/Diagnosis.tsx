import { useEffect, useState } from "react";
import { useRead } from "./lab";
type Certificate = {
  board?: string[];
  witness_positions?: number[][];
  physical?: string;
  distance?: number;
  slack?: number;
  budget: number;
  witness?: string[];
  regret?: number;
  position?: number[];
};
type Action = {
  action: string;
  before: Certificate;
  alternatives: Record<string, Certificate>;
  selected: Certificate;
};
type Entry = { id: string; game: string; layout: string; labels: string[] };
type Report = {
  episode: string;
  frames: { board: string[]; event: string }[];
  actions: Action[];
  events: Record<string, number>;
  ending: string;
  timeline: unknown[];
  persistence: unknown;
  evidence: unknown;
  last_active_menu?: { alternatives: Record<string, Certificate> };
  branches: unknown[];
  labels: string[];
};
export function Diagnosis() {
  const { data: list } = useRead<Entry[]>("/api/diagnosis");
  const [game, G] = useState(""),
    [layout, L] = useState(""),
    [label, F] = useState(""),
    [id, I] = useState(""),
    [step, S] = useState(0),
    [alt, A] = useState("");
  const [playing, setPlaying] = useState(false);
  const items = (list || []).filter(
    (r) =>
      (!game || r.game === game) &&
      (!layout || r.layout === layout) &&
      (!label || r.labels.includes(label)),
  );
  const selected = items.find((e) => e.id === id) || items[0];
  const { data: r } = useRead<Report>(
    selected ? "/api/diagnosis/" + selected.id : "",
  );
  const t = Math.min(step, r?.actions.length || 0),
    a = r?.actions[t],
    choice = a?.alternatives[alt] || a?.selected;
  useEffect(() => {
    if (!playing || !r) return;
    if (t >= r.actions.length || t === r.events.avoidable_loss - 1) {
      setPlaying(false);
      return;
    }
    const timer = window.setTimeout(() => S(t + 1), 500);
    return () => clearTimeout(timer);
  }, [playing, r, t]);
  const firstLoss = Math.min(
    r?.events.budget_loss ?? Infinity,
    r?.events.physical_loss ?? Infinity,
  );
  return (
    <section className="panel" style={{ padding: "1rem" }}>
      {(
        [
          ["Game", game, G, list?.map((e) => e.game)],
          ["Layout", layout, L, list?.map((e) => e.layout)],
          ["Category", label, F, list?.flatMap((e) => e.labels)],
        ] as const
      ).map(([k, v, set, values]) => (
        <label key={k}>
          {k}{" "}
          <select
            aria-label={k}
            value={v}
            onChange={(e) => {
              set(e.target.value);
              S(0);
            }}
          >
            <option value="">All</option>
            {[...new Set(values)].map((x) => (
              <option key={x}>{x}</option>
            ))}
          </select>{" "}
        </label>
      ))}
      <label>
        Episode{" "}
        <select
          value={selected?.id || ""}
          onChange={(e) => {
            I(e.target.value);
            S(0);
          }}
        >
          {items.map((e) => (
            <option key={e.id}>{e.id}</option>
          ))}
        </select>
      </label>
      {r ? (
        <>
          <h2>Observed trajectory</h2>
          <pre>{r.frames[t].board.join("\n")}</pre>
          <p>
            Boundary {t} of {r.actions.length} · {a?.action || r.ending} ·{" "}
            {r.frames[t].event}
          </p>
          <button disabled={!t} onClick={() => S(t - 1)}>
            Previous
          </button>
          <button disabled={t === r.actions.length} onClick={() => S(t + 1)}>
            Next
          </button>
          <button
            disabled={!r.events.avoidable_loss}
            onClick={() => S(r.events.avoidable_loss - 1)}
          >
            Before decisive action
          </button>
          <button
            disabled={t === r.actions.length}
            onClick={() => setPlaying(!playing)}
          >
            {playing ? "Pause replay" : "Play to decisive action"}
          </button>
          <button
            disabled={!Number.isFinite(firstLoss)}
            onClick={() => {
              setPlaying(false);
              S(firstLoss);
            }}
          >
            Jump to first loss
          </button>
          <h2>Solver-certified alternatives</h2>
          {!a && r.last_active_menu && (
            <p>
              Legal alternatives at the last active boundary:{" "}
              {Object.entries(r.last_active_menu.alternatives)
                .map(
                  ([name, v]) =>
                    name + " (" + (v.physical ?? "voluntary exit") + ")",
                )
                .join(" · ")}
            </p>
          )}
          {a && (
            <>
              <select
                aria-label="Alternative"
                value={a.alternatives[alt] ? alt : a.action}
                onChange={(e) => A(e.target.value)}
              >
                {Object.keys(a.alternatives).map((k) => (
                  <option key={k}>{k}</option>
                ))}
              </select>
              <div style={{ display: "flex", gap: "3rem" }}>
                <div>
                  Observed successor<pre>{a.selected.board?.join("\n")}</pre>
                </div>
                <div>
                  Alternative successor<pre>{choice?.board?.join("\n")}</pre>
                </div>
              </div>
              <p>
                Observed successor distance{" "}
                {a.selected.distance ?? "unavailable"} · Alternative distance{" "}
                {choice?.distance ?? "unavailable"} · Budget {choice?.budget} ·
                Slack {choice?.slack ?? "unavailable"} · Regret{" "}
                {choice?.regret ?? "unavailable"}
              </p>
              {choice?.witness_positions?.length && (
                <svg
                  aria-label="Shortest witness path"
                  width="240"
                  height="90"
                  viewBox={
                    "-1 -1 " +
                    ((choice.board?.[0].length || 8) + 1) +
                    " " +
                    ((choice.board?.length || 5) + 1)
                  }
                >
                  <polyline
                    points={choice.witness_positions
                      .map((p) => p.join(","))
                      .join(" ")}
                    fill="none"
                    stroke="#69ded5"
                    strokeWidth=".16"
                  />
                </svg>
              )}
              <p>
                Shortest witness {choice?.witness?.join(" → ") || "unavailable"}
              </p>
            </>
          )}
          <p>
            {r.events.avoidable_loss
              ? "A preserving alternative existed at action " +
                r.events.avoidable_loss +
                "."
              : "No single avoidable loss was certified."}{" "}
            Internal cause is unknown.
          </p>
          <details>
            <summary>Boundary measurements and persistence</summary>
            <pre>{JSON.stringify([r.timeline[t], r.persistence], null, 2)}</pre>
          </details>
          <details>
            <summary>
              Model-generated interventions ({r.branches.length})
            </summary>
            <pre>{JSON.stringify(r.branches, null, 2)}</pre>
          </details>
          <details>
            <summary>Observed milestones and unconfirmed explanations</summary>
            <pre>{JSON.stringify(r.evidence, null, 2)}</pre>
          </details>
          <a href={"/api/diagnosis/" + r.episode} download>
            Download certificate
          </a>
        </>
      ) : (
        <p>No matching imported certificate.</p>
      )}
    </section>
  );
}
