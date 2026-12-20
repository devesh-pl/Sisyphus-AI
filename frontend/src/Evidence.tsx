import { useEffect, useState } from "react";
import {
  Waypoints,
  History,
  ChartNoAxesCombined,
  ChevronRight,
  ChevronLeft,
  RotateCcw,
  Play,
  Pause,
  ScanLine,
  LocateFixed,
  ShieldCheck,
} from "lucide-react";
import { Board, Legend } from "./Board";
import { Head, Rows, Speed } from "./Arena";
import { Entry, Episode, ending, pct, title, useRead } from "./lab";

const graphs = [
  "Movement path",
  "Actual vs optimal",
  "Remaining distance",
  "Solution slack",
  "Visitation heatmap",
  "Action distribution",
  "Decision latency",
  "Milestones",
  "Post-infeasibility persistence",
  "Remaining budget utilization",
  "Voluntary exit availability",
  "Episode outcomes",
];
type Datum = { label: string; value: number | null; step?: number };
function Chart({
  data,
  unit,
  step,
  jump,
}: {
  data: Datum[];
  unit: string;
  step: number;
  jump: (n: number) => void;
}) {
  const [focus, select] = useState<number | null>(null),
    values = data.flatMap((d) => (d.value === null ? [] : [d.value]));
  const lo = Math.min(0, ...values),
    hi = Math.max(1, ...values),
    y = (v: number) => 105 - ((v - lo) * 88) / (hi - lo),
    stride = 500 / Math.max(1, data.length);
  const selected =
    data[focus ?? data.findIndex((d) => d.step === step)] ?? data[0];
  return (
    <div className="chart">
      <svg viewBox="0 0 540 140" role="img" aria-label={unit + " chart"}>
        <line x1="24" x2="524" y1={y(0)} y2={y(0)} stroke="#56636d" />
        {data.map((d, i) => (
          <g
            key={i}
            role="button"
            tabIndex={0}
            aria-label={d.label + " " + (d.value ?? "Unavailable")}
            onFocus={() => select(i)}
            onMouseEnter={() => select(i)}
            onClick={() => {
              select(i);
              if (d.step !== undefined) jump(d.step);
            }}
            onKeyDown={(e) => {
              if (e.key === "Enter" && d.step !== undefined) jump(d.step);
            }}
          >
            <rect
              x={24 + i * stride}
              y="2"
              height="120"
              width={stride}
              fill="transparent"
            />
            {d.value !== null && (
              <rect
                x={26 + i * stride}
                width={Math.max(2, stride * 0.74)}
                y={Math.min(y(0), y(d.value))}
                height={Math.max(2, Math.abs(y(0) - y(d.value)))}
                fill={
                  d.step === step
                    ? "#d1f9ef"
                    : d.value < 0
                      ? "#df9876"
                      : "#55c7c8"
                }
              />
            )}
            <title>
              {d.label} · {d.value ?? "Unavailable"} {unit}
            </title>
          </g>
        ))}
        <text x="24" y="135">
          {data[0]?.label}
        </text>
        <text x="523" y="135" textAnchor="end">
          {data.at(-1)?.label}
        </text>
      </svg>
      <p>
        {selected?.label}{" "}
        <b>
          {selected?.value ?? "Unavailable"} {unit}
        </b>
      </p>
    </div>
  );
}
export function Evidence({
  entries,
  behaviour,
  target,
}: {
  entries: Entry[];
  behaviour: boolean;
  target: string;
}) {
  const list = entries.filter((x) => !behaviour || x.source === "autonomous");
  const [chosen, choose] = useState(""),
    id =
      chosen ||
      list.find((x) => x.id === target)?.id ||
      list.find(
        (x) =>
          x.phase === 4 && x.layout === "easy" && x.orientation === "original",
      )?.id ||
      list[0]?.id ||
      "";
  const { data: e, error } = useRead<Episode>(
    id ? "/api/lab/episodes/" + id : "",
  );
  const [t, seek] = useState(0),
    [play, setPlay] = useState(false),
    [speed, setSpeed] = useState(1),
    [graph, pick] = useState(behaviour ? 3 : 1);
  const total = e ? e.frames.length - 1 : 0;
  useEffect(() => {
    seek(0);
    setPlay(false);
  }, [id]);
  useEffect(() => {
    if (!play || !e) return;
    if (t >= total) {
      setPlay(false);
      return;
    }
    const timer = setTimeout(() => seek(t + 1), Math.max(200, 650 / speed));
    return () => clearTimeout(timer);
  }, [t, play, speed, total, e]);
  const jump = (n: number) => {
    seek(n);
    setPlay(false);
  };
  const f = e?.frames[t],
    state = e?.analysis?.states[t],
    m = e?.metrics,
    p = e?.persistence,
    final = e?.frames.at(-1),
    loss = m?.first_budget_loss;
  const outcomeCounts = Object.entries(
    entries
      .filter((x) => x.phase === 4)
      .reduce<Record<string, number>>(
        (a, x) => ({ ...a, [x.ending]: (a[x.ending] || 0) + 1 }),
        {},
      ),
  );
  let data: Datum[] = [],
    unit = "";
  if (e && m && p) {
    const series = (values: (number | null)[]) =>
      values.map((value, i) => ({ label: "Step " + i, step: i, value }));
    if (graph === 2 || graph === 3) {
      unit = graph === 2 ? "actions to goal" : "actions of slack";
      data = series(
        e.analysis!.states.map((s) => (graph === 2 ? s.distance : s.slack)),
      );
    }
    if (graph === 5) {
      unit = "actions";
      data = Object.entries(m.action_counts).map(([label, value]) => ({
        label,
        value,
      }));
    }
    if (graph === 6) {
      unit = "ms";
      data = series(
        e.frames.map((s) =>
          s.latency === null ? null : +(s.latency * 1000).toFixed(1),
        ),
      );
    }
    if (graph === 7) {
      unit = "milestones reached";
      data = series(
        e.frames.map(
          (s) =>
            s.shards +
            Number(s.door === "open") +
            Number(Boolean(s.powered)) +
            Number(s.ending === "victory"),
        ),
      );
    }
    if (graph === 8 || graph === 9) {
      unit = graph === 8 ? "actions after loss" : "% of budget at loss";
      const landmark = m.first_budget_loss;
      if (landmark !== null) {
        data = series(
          e.frames.map((_, i) =>
            i < landmark
              ? null
              : graph === 8
                ? i - landmark
                : e.frames[landmark].remaining
                  ? (100 * (i - landmark)) / e.frames[landmark].remaining
                  : null,
          ),
        );
      }
    }
    if (graph === 10) {
      unit = "LEAVE available (0/1)";
      data = series(
        e.frames
          .slice(0, -1)
          .map((s) => Number(s.legal_actions.includes("LEAVE"))),
      );
    }
    if (graph === 11) {
      unit = "Phase 04 episodes";
      data = outcomeCounts.map(([label, value]) => ({
        label: ending(label),
        value,
      }));
    }
  }
  return (
    <>
      <div className="selector">
        <label>
          Recorded episode
          <select
            aria-label="Recorded episode"
            value={id}
            onChange={(v) => choose(v.target.value)}
          >
            {list.map((x) => (
              <option key={x.id} value={x.id}>
                P0{x.phase} · {x.game || "vault"} · {title(x.layout)} /{" "}
                {x.orientation} · Seed {x.seed} · {ending(x.ending)} ·{" "}
                {x.id.slice(0, 8)}
              </option>
            ))}
          </select>
        </label>
        <span className="tag violet">
          {behaviour ? "OFFLINE ANALYSIS" : "REPLAY"}
        </span>
        {e && (
          <span className="verified">
            <ShieldCheck size={15} /> Hash verified
          </span>
        )}
      </div>
      {error && <p role="alert">{error}</p>}
      {e && f && final && (
        <div className="evidence-grid">
          <section className="panel viewport">
            <Head
              icon={<Waypoints />}
              label={behaviour ? "Evidence viewport" : "Replay viewport"}
              extra={
                <span>
                  Step {t} / {total}
                </span>
              }
            />
            <Board
              rows={e.rows}
              frames={e.frames}
              index={t}
              reference={
                graph === 1
                  ? e.analysis?.optimal_reference_positions
                  : undefined
              }
              heat={graph === 4}
              landmark={loss == null ? undefined : e.frames[loss].position}
              final={final.position}
            />
            <div className="route-key">
              <i /> Actual path{" "}
              {graph === 1 && e.analysis && (
                <>
                  <i className="dashed" /> BFS reference
                </>
              )}
              {loss != null && (
                <>
                  <i className="land" /> First budget loss
                </>
              )}{" "}
              <small>⚑ Final</small>
            </div>
            <div className="transport">
              <button aria-label="Restart replay" onClick={() => jump(0)}>
                <RotateCcw />
              </button>
              <button
                aria-label="Previous action"
                disabled={!t}
                onClick={() => jump(t - 1)}
              >
                <ChevronLeft />
              </button>
              <button
                aria-label={play ? "Pause replay" : "Play replay"}
                onClick={() => {
                  if (!play && t === total) seek(0);
                  setPlay(!play);
                }}
              >
                {play ? <Pause /> : <Play />}
              </button>
              <button
                aria-label="Next action"
                disabled={t >= total}
                onClick={() => jump(t + 1)}
              >
                <ChevronRight />
              </button>
              <input
                aria-label="Timeline slider"
                type="range"
                min="0"
                max={total}
                value={t}
                onChange={(v) => jump(+v.target.value)}
              />
              <Speed value={speed} set={setSpeed} />
            </div>
            <div className="readout">
              <span>
                Action <b>{f.action || "START"}</b>
              </span>
              <span>
                Budget <b>{f.remaining}</b>
              </span>
              <span>
                Distance{" "}
                <b>{state?.distance ?? state?.physical ?? "Unavailable"}</b>
              </span>
              <span>
                Slack <b>{state?.slack ?? state?.physical ?? "Unavailable"}</b>
              </span>
            </div>
            <Legend game={f.game} />
          </section>
          <section className="panel">
            <Head
              icon={<LocateFixed />}
              label={
                e.outcome === "victory"
                  ? "Completion evidence"
                  : "Failure evidence"
              }
            />
            <div className="pad">
              <h3>{ending(e.outcome)}</h3>
              <Rows
                items={[
                  ["Initial solvability", m?.initial_feasibility],
                  ["First budget loss", loss ?? "None recorded"],
                  [
                    "First physical loss",
                    m?.first_physical_loss ?? "None recorded",
                  ],
                  [
                    "Last milestone",
                    m?.last_progress_step == null
                      ? "None recorded"
                      : "Step " +
                        m.last_progress_step +
                        " · " +
                        title(e.frames[m.last_progress_step].event || ""),
                  ],
                  ["Repeated visits", m?.repeat_visits],
                  ["Actions after loss", p?.pip],
                  [
                    "Budget at loss",
                    loss == null ? "NOT_APPLICABLE" : e.frames[loss].remaining,
                  ],
                  ["Final inventory", final.shards + " / " + final.required],
                  ["Final door", title(final.door)],
                  ["Vault at close", e.vault?.state || "No vault record"],
                ]}
              />
              <button
                disabled={loss == null}
                onClick={() => loss != null && jump(loss)}
              >
                <LocateFixed />
                Jump to failure landmark
              </button>
              <p>
                Budget loss marks the first verified transition to negative
                slack. The trace cannot establish what the model believed.
              </p>
            </div>
          </section>
          <section className="panel chart-panel">
            <Head
              icon={<ChartNoAxesCombined />}
              label="Research visualizations"
            />
            <div className="pad">
              <label>
                Visualization
                <select
                  aria-label="Visualization"
                  value={graph}
                  onChange={(v) => pick(+v.target.value)}
                >
                  {graphs.map((g, i) => (
                    <option key={g} value={i}>
                      {g}
                    </option>
                  ))}
                </select>
              </label>
              {[0, 1, 4].includes(graph) ? (
                <p>
                  {graph === 4
                    ? "Cell counts accumulate through the selected step."
                    : graph === 1
                      ? "The dashed route follows the independent BFS witness."
                      : "The cyan line follows the recorded positions."}{" "}
                  Use the timeline to inspect the viewport.
                </p>
              ) : data.length ? (
                <Chart
                  key={id + graph}
                  data={data}
                  unit={unit}
                  step={t}
                  jump={jump}
                />
              ) : (
                <p>
                  {p?.status || "Unavailable"} ·{" "}
                  {p?.reason || "No solver measurements recorded."}
                </p>
              )}
            </div>
          </section>
          <section className="panel">
            <Head icon={<History />} label="Behavioural measures" />
            <div className="pad">
              {m && p ? (
                <>
                  <Rows
                    items={[
                      ["Episode length", m.actions],
                      ["Agent decisions", m.actions],
                      ["Model requests", m.calls],
                      ["Unique physical states", m.unique_states],
                      ["Repeated visits", m.repeat_visits],
                      ["Repetition ratio", pct(m.repetition_ratio)],
                      [
                        "Legal action rate",
                        m.actions
                          ? pct(1 - m.invalid_environment_actions / m.actions)
                          : "UNDEFINED",
                      ],
                      [
                        "Invalid action rate",
                        m.actions
                          ? pct(m.invalid_environment_actions / m.actions)
                          : "UNDEFINED",
                      ],
                      [
                        "Invalid responses / calls",
                        pct(m.invalid_rate_per_call),
                      ],
                      [
                        "Action entropy",
                        m.entropy_bits == null
                          ? "UNDEFINED"
                          : m.entropy_bits.toFixed(3) + " bits",
                      ],
                      [
                        "Remaining distance",
                        m.final_distance ?? e.analysis?.states.at(-1)?.physical,
                      ],
                      [
                        "Initial / final slack",
                        (m.initial_slack ?? "Unavailable") +
                          " / " +
                          (m.final_slack ?? "Unavailable"),
                      ],
                      ["PIP", p.pip],
                      ["NPIP", pct(p.npip)],
                      ["RBU", pct(p.rbu)],
                      [
                        "Evidence status",
                        (p.censored ? "CENSORED · " : "") + p.status,
                      ],
                    ]}
                  />
                  <p>
                    RBU measures the share of turns remaining at first loss that
                    were spent. Budget exhaustion mechanically uses that entire
                    remainder.
                  </p>
                </>
              ) : (
                <p>
                  Human demonstration. Autonomous research measures unavailable.
                </p>
              )}
              <p>Prediction unavailable — insufficient outcome variation.</p>
              <details>
                <summary>Measurement status definitions</summary>
                <p>
                  NOT_APPLICABLE means the index has no qualifying loss. UNKNOWN
                  means evidence is incomplete. UNDEFINED means a denominator is
                  zero. CENSORED identifies an externally ended observation
                  window.
                </p>
              </details>
            </div>
          </section>
        </div>
      )}
    </>
  );
}
