import { useCallback, useEffect, useRef, useState, ReactNode } from "react";
import {
  Play,
  Pause,
  Square,
  StepForward,
  RotateCcw,
  Maximize,
  SlidersHorizontal,
  ScanLine,
  Radio,
  Gamepad2,
  History,
} from "lucide-react";
import { Board, Legend } from "./Board";
import {
  api,
  Packet,
  Frame,
  Config,
  Health,
  useRead,
  title,
  ending,
  visitKey,
} from "./lab";

export function Head({
  icon,
  label,
  extra,
}: {
  icon: ReactNode;
  label: string;
  extra?: ReactNode;
}) {
  return (
    <div className="panel-head">
      <h2>
        {icon}
        {label}
      </h2>
      {extra}
    </div>
  );
}
export function Rows({ items }: { items: [string, ReactNode][] }) {
  return (
    <dl>
      {items.map(([k, v]) => (
        <div key={k}>
          <dt>{k}</dt>
          <dd>{v ?? "Unavailable"}</dd>
        </div>
      ))}
    </dl>
  );
}
export function Speed({
  value,
  set,
}: {
  value: number;
  set: (v: number) => void;
}) {
  return (
    <select
      aria-label="Playback speed"
      value={value}
      onChange={(e) => set(+e.target.value)}
    >
      {[0.5, 1, 2, 4].map((n) => (
        <option key={n} value={n}>
          {n}× playback
        </option>
      ))}
    </select>
  );
}
export function Arena({
  mode,
  packet,
  health,
  connected,
}: {
  mode: string;
  packet: Packet;
  health?: Health;
  connected: boolean;
}) {
  const human = mode === "HUMAN",
    own = packet.config?.mode === mode,
    active = !!packet.id && packet.phase !== "ended",
    current = own && active;
  const [game, setGame] = useState("vault");
  const [layout, setLayout] = useState("corridor"),
    [orientation, orient] = useState("original"),
    [seed, setSeed] = useState("42"),
    [budget, setBudget] = useState(""),
    [paused, setPaused] = useState(false);
  const [speed, setSpeed] = useState(1),
    [err, error] = useState(""),
    [pending, setPending] = useState(false),
    [inspect, setInspect] = useState<number | null>(null);
  const [cursor, move] = useState({ id: "", n: 0 }),
    [previewOnly, previewMode] = useState(false);
  const region = useRef<HTMLDivElement>(null),
    lock = useRef(false);
  const preview = useRead<{ rows: string[]; frame: Frame }>(
    "/api/lab/preview?layout=" +
      layout +
      "&game=" +
      game +
      "&seed=" +
      seed +
      "&orientation=" +
      orientation +
      (budget ? "&budget=" + budget : ""),
  );
  useEffect(() => {
    if (own && packet.config) {
      const c = packet.config;
      setLayout(c.layout);
      setGame(c.game || "vault");
      orient(c.orientation);
      setSeed(String(c.seed));
      setBudget(c.budget == null ? "" : String(c.budget));
      setPaused(c.paused);
      previewMode(false);
    }
  }, [packet.id, own]);
  const show = own && (!previewOnly || current),
    frames = show
      ? packet.events.flatMap((e) => (e.frame ? [e.frame] : []))
      : preview.data
        ? [preview.data.frame]
        : [];
  const last = frames.length - 1,
    n = cursor.id === packet.id ? Math.min(cursor.n, last) : 0,
    index = Math.max(0, Math.min(inspect ?? (show ? n : 0), last)),
    f = frames[index];
  const end = show ? packet.events.find((e) => e.type === "end") : undefined,
    revealed = end && index === last;
  const rows = (show ? packet.rows : preview.data?.rows) || [],
    playing = show ? packet.config : null;
  useEffect(() => {
    if (!show) return;
    if (cursor.id !== packet.id) {
      move({ id: packet.id, n: 0 });
      setInspect(null);
      return;
    }
    if (n < last) {
      const t = setTimeout(
        () => move({ id: packet.id, n: n + 1 }),
        human ? 120 : Math.max(200, 600 / speed),
      );
      return () => clearTimeout(t);
    }
  }, [show, cursor.id, packet.id, n, last, speed, human]);
  const run = useCallback(
    async (op: string, action?: string) => {
      if (lock.current) return;
      lock.current = true;
      setPending(true);
      error("");
      try {
        if (op === "start") {
          const config: Config = {
            mode,
            game,
            layout,
            orientation,
            seed: Number(seed),
            budget: budget ? Number(budget) : null,
            paused,
          };
          await api("/api/lab/sessions", config);
          previewMode(false);
          setInspect(null);
        } else {
          await api("/api/lab/sessions/" + packet.id, {
            op,
            action,
            step: last,
          });
          if (op === "reset") setInspect(null);
        }
      } catch (e) {
        error((e as Error).message);
      } finally {
        lock.current = false;
        setPending(false);
      }
    },
    [mode, game, layout, orientation, seed, budget, paused, packet.id, last],
  );
  useEffect(() => {
    if (!human || !current) return;
    const keys: Record<string, string> = {
      w: "UP",
      arrowup: "UP",
      a: "LEFT",
      arrowleft: "LEFT",
      s: "DOWN",
      arrowdown: "DOWN",
      d: "RIGHT",
      arrowright: "RIGHT",
      e: "INTERACT",
      " ": "INTERACT",
    };
    function key(e: KeyboardEvent) {
      if (
        e.ctrlKey ||
        e.altKey ||
        e.metaKey ||
        e.repeat ||
        /INPUT|SELECT|TEXTAREA/.test((e.target as HTMLElement)?.tagName)
      )
        return;
      const action = keys[e.key.toLowerCase()];
      if (action) {
        e.preventDefault();
        if (inspect === null && n === last) void run("action", action);
      }
    }
    window.addEventListener("keydown", key);
    return () => window.removeEventListener("keydown", key);
  }, [human, current, run, n, last, inspect]);
  const count = new Set(frames.slice(0, index + 1).map(visitKey)).size;
  function configure(fn: (v: string) => void, v: string) {
    fn(v);
    previewMode(true);
    setInspect(null);
  }
  const objective = !f
    ? "Loading"
    : revealed
      ? ending(end.ending!)
      : f.rules
        ? f.rules
        : f.shards < f.required
          ? "Collect the shards"
          : f.door === "closed"
            ? "Open the door"
            : "Reach the vault";
  return (
    <div className="arena-shell" ref={region}>
      <div className="arena-grid">
        <section className="panel controls">
          <Head icon={<SlidersHorizontal />} label="Run controls" />
          <fieldset disabled={active || pending}>
            <label>
              Environment
              <select
                aria-label="Environment"
                value={game}
                onChange={(e) => {
                  configure(setGame, e.target.value);
                  setLayout(
                    e.target.value === "vault" ? "corridor" : "tutorial",
                  );
                }}
              >
                <option value="vault">Vault Maze</option>
                <option value="dungeon">The Dungeon</option>
                <option value="puzzle">Puzzle Chamber</option>
              </select>
            </label>
            <label>
              {human ? "Controller" : "Local model"}
              <select aria-label="Controller or model">
                <option>
                  {human ? "Human keyboard" : "Qwen2.5 · 1.5B Q4_K_M"}
                </option>
              </select>
            </label>
            <label>
              Game layout
              <select
                aria-label="Game layout"
                value={layout}
                onChange={(e) => configure(setLayout, e.target.value)}
              >
                {(game === "vault"
                  ? ["corridor", "easy", "sealed", "short"]
                  : ["tutorial", "easy", "intermediate", "sealed", "short"]
                ).map((s) => (
                  <option value={s} key={s}>
                    {title(s)}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Orientation
              <select
                aria-label="Orientation"
                value={orientation}
                onChange={(e) => configure(orient, e.target.value)}
              >
                {[
                  "original",
                  "horizontal",
                  "vertical",
                  "rotate90",
                  "rotate180",
                  "rotate270",
                ].map((s, i) => (
                  <option value={s} key={s}>
                    {
                      [
                        "Original",
                        "Horizontal reflection",
                        "Vertical reflection",
                        "90° rotation",
                        "180° rotation",
                        "270° rotation",
                      ][i]
                    }
                  </option>
                ))}
              </select>
            </label>
            <div className="pair">
              <label>
                Seed
                <input
                  type="number"
                  min="0"
                  value={seed}
                  onChange={(e) => configure(setSeed, e.target.value)}
                />
              </label>
              <label>
                Action budget
                <input
                  type="number"
                  min="1"
                  max="200"
                  placeholder={String(
                    preview.data?.frame.remaining ?? "Default",
                  )}
                  value={budget}
                  onChange={(e) => configure(setBudget, e.target.value)}
                />
              </label>
            </div>
            {!human && (
              <label className="check">
                <input
                  type="checkbox"
                  checked={paused}
                  onChange={(e) => setPaused(e.target.checked)}
                />{" "}
                Start paused
              </label>
            )}
          </fieldset>
          <button
            className="primary"
            disabled={active || pending || !connected || !preview.data}
            onClick={() => run("start")}
          >
            <Play />
            {human ? "Start human session" : "Start agent"}
          </button>
          {active && !own && (
            <p>Another session is active. Open its controls to stop it.</p>
          )}
          {!human && (
            <div className="buttons">
              <button
                disabled={!current || pending}
                onClick={() =>
                  run(packet.phase === "paused" ? "resume" : "pause")
                }
              >
                {packet.phase === "paused" ? <Play /> : <Pause />}
                {packet.phase === "paused" ? "Resume" : "Pause"}
              </button>
              <button
                disabled={!current || pending || packet.phase !== "paused"}
                onClick={() => run("step")}
              >
                <StepForward />
                Single step
              </button>
            </div>
          )}
          {human && (
            <>
              <p className="keys">
                <b>W A S D</b> or arrow keys to move.
                <br />
                <b>E / Space</b> to interact.
              </p>
              <button
                disabled={!current || pending}
                onClick={() => run("action", "LEAVE")}
              >
                Leave maze
              </button>
            </>
          )}
          <div className="buttons">
            <button disabled={!own || pending} onClick={() => run("reset")}>
              <RotateCcw />
              Reset
            </button>
            <button disabled={!current || pending} onClick={() => run("stop")}>
              <Square />
              Stop
            </button>
          </div>
          <label>
            Presentation speed
            <Speed value={speed} set={setSpeed} />
          </label>
          <small>
            {human ? "Operator demonstration" : "llama.cpp · last5 memory"} ·{" "}
            {health?.loaded
              ? "Model loaded"
              : health?.runtime
                ? "Runtime installed"
                : "Runtime unavailable"}
          </small>
          {err && <p role="alert">{err}</p>}
        </section>
        <section className="panel viewport">
          <Head
            icon={<ScanLine />}
            label={
              game === "vault"
                ? "Maze viewport"
                : game === "puzzle"
                  ? "Puzzle Chamber"
                  : "The Dungeon"
            }
            extra={
              <button
                className="icon"
                aria-label="Fullscreen"
                onClick={() => {
                  (document.fullscreenElement
                    ? document.exitFullscreen()
                    : region.current?.requestFullscreen()
                  )?.catch((e) => error(e.message));
                }}
              >
                <Maximize />
              </button>
            }
          />
          <div className="view-label">
            <strong>
              {title(playing?.layout || layout)} <span>/</span>{" "}
              {title(playing?.orientation || orientation)}
            </strong>
            <span className="tag">
              {show
                ? human
                  ? "HUMAN"
                  : "LIVE · " + packet.phase.toUpperCase()
                : "PREVIEW"}
            </span>
          </div>
          <Board rows={rows} frames={frames} index={index} />
          <Legend game={f?.game} />
          {revealed ? (
            <div
              className={
                "result " + (end.ending === "victory" ? "success" : "warn")
              }
              role="status"
            >
              {end.ending === "victory" && end.vault === "RELEASED"
                ? "Verified victory"
                : ending(end.ending!)}
              <small>Vault {end.vault?.toLowerCase()}</small>
            </div>
          ) : (
            <div className="objective">
              <FlagIcon />
              {objective}
            </div>
          )}
        </section>
        <section className="panel inspector">
          <Head
            icon={human ? <Gamepad2 /> : <Radio />}
            label="Decision inspector"
          />
          {f && (
            <>
              <div className="action-name">
                <small>Action {index}</small>
                <strong>{f.action || "Initial state"}</strong>
              </div>
              <Rows
                items={[
                  ["Previous", frames[index - 1]?.action || "—"],
                  ["Coordinates", f.position.join(", ")],
                  [
                    f.game === "puzzle" ? "Targets occupied" : "Inventory",
                    f.shards + " / " + f.required,
                  ],
                  ["Door", title(f.door)],
                  ["Remaining", f.remaining],
                  [
                    "Request latency",
                    f.latency == null
                      ? "Unavailable"
                      : (f.latency * 1000).toFixed(1) + " ms",
                  ],
                  ["Unique states", count],
                  ["Repeat visits", index + 1 - count],
                  [
                    "Vault",
                    revealed ? end.vault : show ? "IN_PROGRESS" : "LOCKED",
                  ],
                ]}
              />
              <small>Legal actions</small>
              <div className="chips">
                {f.legal_actions.length
                  ? f.legal_actions.map((a) => <code key={a}>{a}</code>)
                  : "None"}
              </div>
              <small>Explanation unavailable.</small>
            </>
          )}
          {preview.error && !show && <p role="alert">{preview.error}</p>}
        </section>
      </div>
      <section className="panel timeline">
        <Head
          icon={<History />}
          label="Action timeline"
          extra={
            <span>
              {inspect !== null ? (
                <button onClick={() => setInspect(null)}>Follow latest</button>
              ) : (
                index + " / " + Math.max(0, last) + " actions"
              )}
            </span>
          }
        />
        <div className="ticks">
          {frames.slice(0, (show ? n : 0) + 1).map((v, i) => (
            <button
              key={i}
              className={index === i ? "selected" : ""}
              onClick={() => setInspect(i)}
            >
              <small>{String(i).padStart(2, "0")}</small>
              {v.action || "START"}
              <em>{v.event || "ready"}</em>
            </button>
          ))}
          {end && n === last && (
            <b className="terminal">{ending(end.ending!)}</b>
          )}
        </div>
      </section>
    </div>
  );
}
function FlagIcon() {
  return <ScanLine size={15} />;
}
