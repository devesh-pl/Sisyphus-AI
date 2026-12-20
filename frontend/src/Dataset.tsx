import { useState } from "react";
import { useRead } from "./lab";

type RecordRow = Record<string, unknown>;
type Index = {
  episodes: RecordRow[];
  validation: RecordRow[];
  missing: Record<string, number>;
};
const filters = [
  "game",
  "model",
  "layout",
  "orientation",
  "source",
  "outcome",
  "phase",
  "budget",
  "eligibility",
];
const views = {
  decision_attempts: "Decision attempts",
  transitions: "Transitions",
  failure_events: "Failure events",
  observable_features: "Observable features",
  solver_evaluations: "Privileged evaluation",
  prediction_targets: "Prediction targets",
};

function display(value: unknown) {
  if (value == null) return "Unavailable";
  return typeof value === "object" ? JSON.stringify(value) : String(value);
}

/** Scrollable data grid with stable ordering and within-table pagination. */
function Grid({ rows }: { rows: RecordRow[] }) {
  const [page, setPage] = useState(0);
  if (!rows.length) return <p>No records.</p>;
  const columns = Object.keys(rows[0]);
  return (
    <>
      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              {columns.map((k) => (
                <th key={k}>{k}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.slice(page * 12, page * 12 + 12).map((r, i) => (
              <tr key={i}>
                {columns.map((k) => (
                  <td key={k}>{display(r[k])}</td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <small>
        {page * 12 + 1}–{Math.min(rows.length, page * 12 + 12)} of {rows.length}{" "}
        records{" "}
      </small>
      <button disabled={!page} onClick={() => setPage(page - 1)}>
        Previous
      </button>
      <button
        disabled={(page + 1) * 12 >= rows.length}
        onClick={() => setPage(page + 1)}
      >
        Next
      </button>
    </>
  );
}

/** Inspect actual imported records and navigate to the verified replay of the selected episode. */
export function Dataset() {
  const { data, error } = useRead<Index>("/api/dataset");
  const [filter, setFilter] = useState<Record<string, string>>({});
  const [episode, select] = useState("");
  const [view, setView] = useState("decision_attempts");
  const filtered = (data?.episodes || []).filter((r) =>
    filters.every((k) => !filter[k] || display(r[k]) === filter[k]),
  );
  const chosen = filtered.find((r) => r.id === episode) || filtered[0];
  const id = chosen ? String(chosen.id) : "";
  const detail = useRead<RecordRow[]>(
    id ? "/api/dataset/" + id + "/" + view : "",
  );
  if (error) return <p role="alert">{error}</p>;
  if (!data) return <p>Loading dataset…</p>;
  return (
    <div className="dataset">
      <section className="panel">
        <h2>Engineering episodes</h2>
        <p>
          {data.episodes.length} imported ·{" "}
          {data.validation.filter((r) => r.status === "verified").length}{" "}
          verified ·{" "}
          {data.validation.filter((r) => r.status !== "verified").length}{" "}
          quarantined
        </p>
        {data.episodes.length === 0 && (
          <p>
            Run <code>make dataset-import</code> to populate the explorer.
          </p>
        )}
        <div className="dataset-filters">
          {filters.map((k) => (
            <label key={k}>
              {k}
              <select
                aria-label={k}
                value={filter[k] || ""}
                onChange={(e) => setFilter({ ...filter, [k]: e.target.value })}
              >
                <option value="">All</option>
                {[...new Set(data.episodes.map((r) => display(r[k])))]
                  .sort()
                  .map((v) => (
                    <option key={v}>{v}</option>
                  ))}
              </select>
            </label>
          ))}
        </div>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                {[
                  "Episode",
                  "Game",
                  "Layout",
                  "Source",
                  "Outcome",
                  "Actions",
                  "Calls",
                ].map((k) => (
                  <th key={k}>{k}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {filtered.map((r) => (
                <tr key={String(r.id)}>
                  <td>
                    <button
                      aria-pressed={id === r.id}
                      onClick={() => select(String(r.id))}
                    >
                      {String(r.id).slice(0, 10)}
                    </button>
                  </td>
                  {[
                    "game",
                    "layout",
                    "source",
                    "outcome",
                    "actions",
                    "calls",
                  ].map((k) => (
                    <td key={k}>{display(r[k])}</td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
      {id && (
        <section className="panel">
          <h2>Episode records</h2>
          <p>
            <code>{id}</code> ·{" "}
            <a href={"#replay/" + id}>Open episode replay</a>
          </p>
          <label>
            Record table{" "}
            <select
              aria-label="Record table"
              value={view}
              onChange={(e) => setView(e.target.value)}
            >
              {Object.entries(views).map(([v, n]) => (
                <option key={v} value={v}>
                  {n}
                </option>
              ))}
            </select>
          </label>
          {detail.error ? (
            <p role="alert">{detail.error}</p>
          ) : detail.data ? (
            <Grid key={id + view} rows={detail.data} />
          ) : (
            <p>Loading records…</p>
          )}
        </section>
      )}
      <details className="panel">
        <summary>Missing episode metadata</summary>
        <Grid
          rows={Object.entries(data.missing)
            .filter(([, n]) => n > 0)
            .map(([field, missing]) => ({
              field,
              missing,
              episodes: data.episodes.length,
            }))}
        />
      </details>
    </div>
  );
}
