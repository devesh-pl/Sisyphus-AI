import { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  Activity,
  ArrowUpRight,
  Box,
  ChartNoAxesCombined,
  ChevronRight,
  CircuitBoard,
  Database,
  Gamepad2,
  History,
  KeyRound,
  Layers3,
  LayoutGrid,
  MonitorPlay,
  Orbit,
  Radio,
  ShieldCheck,
  Waypoints,
} from "lucide-react";
import { Arena, Head, Rows } from "./Arena";
import { Board, Legend } from "./Board";
import { Pilot } from "./Pilot";
import { Timing } from "./Timing";
import { Phase10C } from "./Phase10C";
import { Phase10D } from "./Phase10D";
import { Phase10E } from "./Phase10E";
import { Phase11 } from "./Phase11";
import { Diagnosis } from "./Diagnosis";
import { Dataset } from "./Dataset";
import { Evidence } from "./Evidence";
import {
  Audit,
  Entry,
  Frame,
  Health,
  Packet,
  ending,
  title,
  useRead,
  useStream,
} from "./lab";
import "./style.css";

const pages = [
  {
    id: "overview",
    name: "Overview",
    icon: LayoutGrid,
    desc: "Local research console for autonomous navigation and verified completion.",
  },
  {
    id: "live",
    name: "Live Arena",
    icon: Radio,
    desc: "Observe the local agent making each decision in the selected environment.",
  },
  {
    id: "human",
    name: "Human Playground",
    icon: Gamepad2,
    desc: "Operate the same engine with your keyboard. Human demonstrations are recorded separately.",
  },
  {
    id: "replay",
    name: "Episode Replay",
    icon: MonitorPlay,
    desc: "Inspect recorded transitions and compare them with the independent solver.",
  },
  {
    id: "vault",
    name: "Vault Inspector",
    icon: KeyRound,
    desc: "Inspect the verification ledger and sanitized synthetic release confirmations.",
  },
  {
    id: "behaviour",
    name: "Behaviour Analysis",
    icon: ChartNoAxesCombined,
    desc: "Explore descriptive measures from verified decision-boundary states.",
  },
  {
    id: "history",
    name: "Experiment History",
    icon: History,
    desc: "Browse the recorded episodes by source, geometry and terminal outcome.",
  },
  {
    id: "pilot", name: "Research Pilot", icon: Activity, desc: "Compare measured local-model histories and matched feedback branches.",
  },
  {
    id: "diagnosis", name: "Failure Diagnosis", icon: Activity, desc: "Inspect observed decisions and solver-certified alternatives.",
  },
  {
    id: "dataset", name: "Dataset Explorer", icon: Database,
    desc: "Inspect engineering observations, solver evidence and future outcome labels.",
  },
  {
    id: "system",
    name: "System Status",
    icon: CircuitBoard,
    desc: "Inspect the local runtime, model configuration and application health.",
  },
];
function Mark() {
  return (
    <svg width="35" height="35" viewBox="0 0 36 36" aria-hidden="true">
      <rect width="36" height="36" rx="7" fill="#69ded5" />
      <path d="M7 26l10-18h7l-10 18zm11 0 7-12 4 7-3 5z" fill="#10282c" />
    </svg>
  );
}
function Dashboard() {
  const [hash, nav] = useState(location.hash.slice(1)),
    [tick, refresh] = useState(0);
  useEffect(() => {
    const change = () => {
      nav(location.hash.slice(1));
      window.scrollTo(0, 0);
    };
    window.addEventListener("hashchange", change);
    const t = setInterval(() => refresh((n) => n + 1), 5000);
    return () => {
      clearInterval(t);
      window.removeEventListener("hashchange", change);
    };
  }, []);
  const [route, target] = hash.split("/"),
    page = pages.find((x) => x.id === route) || pages[0];
  const { packet, connected } = useStream(),
    token = packet.id + packet.phase;
  const { data: health, error: healthError } = useRead<Health>(
      "/api/lab/status",
      tick + token,
    ),
    { data: db } = useRead<{ schema_version: number; status: string }>(
      "/api/health",
      tick,
    );
  const library = useRead<Entry[]>("/api/lab/episodes", token),
    entries = library.data || [];
  return (
    <>
      <header>
        <div className="brand">
          <Mark />
          <strong>
            Sisyphus <em>Lab</em>
          </strong>
        </div>
        <div className="header-end">
          <span className={"dot " + (connected ? "on" : "")} />
          {connected ? "Stream connected" : "Connecting"}
          <span className="separator" />
          Local workspace
        </div>
      </header>
      <nav aria-label="Main navigation">
        {pages.map((p) => (
          <a
            className={page.id === p.id ? "here" : ""}
            href={"#" + p.id}
            key={p.id}
          >
            <p.icon />
            {p.name}
          </a>
        ))}
      </nav>
      <main>
        <div className="page-title">
          <div>
            <div className="breadcrumb">
              Workspace <ChevronRight size={12} /> {page.name}
            </div>
            <h1>{page.name}</h1>
            <p>{page.desc}</p>
          </div>
          <div className="project-mark">
            <Orbit />
            Environments <b>v1</b>
          </div>
        </div>
        {(healthError || library.error) && (
          <p role="alert">{healthError || library.error}</p>
        )}
        {page.id === "overview" && (
          <Overview entries={entries} health={health} />
        )}
        {(page.id === "live" || page.id === "human") && (
          <Arena
            key={page.id}
            mode={page.id === "live" ? "LIVE" : "HUMAN"}
            packet={packet}
            connected={connected}
            health={health}
          />
        )}
        {(page.id === "replay" || page.id === "behaviour") && (
          <Evidence
            key={page.id + target}
            entries={entries}
            target={target}
            behaviour={page.id === "behaviour"}
          />
        )}
        {page.id === "vault" && <Vault refresh={token + tick} />}
        {page.id === "pilot" && <><Pilot /><Timing /><Phase10C /><Phase10D /><Phase10E /><Phase11 /></>}
        {page.id === "diagnosis" && <Diagnosis />}
        {page.id === "dataset" && <Dataset />}
        {page.id === "history" && <HistoryPage entries={entries} />}
        {page.id === "system" && (
          <System
            health={health}
            packet={packet}
            connected={connected}
            schema={db?.schema_version}
            readiness={db?.status}
          />
        )}
      </main>
    </>
  );
}
function Overview({ entries, health }: { entries: Entry[]; health?: Health }) {
  const { data: preview } = useRead<{ rows: string[]; frame: Frame }>(
    "/api/lab/preview?layout=easy&seed=42",
  );
  return (
    <div className="overview">
      <section className="panel hero">
        <Head
          icon={<ScanIcon />}
          label="Vault Maze environment"
          extra={<span className="tag">ENGINE PREVIEW</span>}
        />
        {preview && (
          <Board rows={preview.rows} frames={[preview.frame]} index={0} />
        )}
        <Legend />
        <div className="hero-foot">
          <div>
            <h3>Easy layout</h3>
            <small>Seed 42 · Original orientation</small>
          </div>
          <a className="btn primary" href="#live">
            Open Live Arena <ArrowUpRight />
          </a>
        </div>
      </section>
      <section className="panel">
        <Head icon={<Activity />} label="Workspace" />
        <div className="pad">
          <div className="number">
            {entries.length}
            <span> recorded episodes</span>
          </div>
          <Rows
            items={[
              [
                "Local model",
                health?.installed ? "Qwen2.5 · 1.5B" : "Unavailable",
              ],
              ["Quantization", "Q4_K_M"],
              ["Session", title(health?.phase || "Loading")],
              ["Controller memory", health?.memory_policy],
            ]}
          />
        </div>
        <div className="quick">
          {[pages[2], pages[3], pages[4]].map((p) => (
            <a key={p.id} href={"#" + p.id}>
              <p.icon />
              {p.name}
              <ChevronRight />
            </a>
          ))}
        </div>
      </section>
      <section className="panel wide">
        <Head
          icon={<History />}
          label="Recent episodes"
          extra={
            <a href="#history">
              View history <ArrowUpRight size={14} />
            </a>
          }
        />
        <Table entries={entries.slice(0, 4)} />
      </section>
    </div>
  );
}
const ScanIcon = Waypoints;
function Table({ entries }: { entries: Entry[] }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            {[
              "Episode",
              "Source",
              "Layout / orientation",
              "Seed",
              "Actions",
              "Outcome",
              "",
            ].map((s) => (
              <th key={s}>{s}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {entries.map((x) => (
            <tr key={x.id}>
              <td className="mono">{x.id.slice(0, 8)}</td>
              <td>
                P0{x.phase} · {x.source}
              </td>
              <td>
                {x.game || "vault"} · {title(x.layout)} / {x.orientation}
              </td>
              <td>{x.seed}</td>
              <td>{x.actions}</td>
              <td>{ending(x.ending)}</td>
              <td>
                <a href={"#replay/" + x.id}>
                  Replay <ArrowUpRight size={13} />
                </a>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
function HistoryPage({ entries }: { entries: Entry[] }) {
  const [source, set] = useState("All");
  return (
    <section className="panel">
      <Head
        icon={<Database />}
        label="Episode register"
        extra={
          <select
            aria-label="Source filter"
            value={source}
            onChange={(e) => set(e.target.value)}
          >
            {["All", ...new Set(entries.map((e) => e.source))].map((s) => (
              <option key={s}>{s}</option>
            ))}
          </select>
        }
      />
      <Table
        entries={entries.filter((x) => source === "All" || x.source === source)}
      />
      <p className="pad">
        Scripted Phase 05 fixtures appear in the Vault Inspector audit timeline.
      </p>
    </section>
  );
}
function Vault({ refresh }: { refresh: string }) {
  const { data, error } = useRead<Audit[]>("/api/lab/audit", refresh);
  const [chosen, set] = useState("");
  const latest = [
      ...new Map((data || []).map((a) => [a.session, a])).values(),
    ].reverse(),
    id = chosen || latest[0]?.session;
  const rows = data?.filter((a) => a.session === id) || [],
    last = rows.at(-1);
  return (
    <>
      {error && <p role="alert">{error}</p>}
      <div className="selector">
        <label>
          Audit session
          <select value={id || ""} onChange={(e) => set(e.target.value)}>
            {latest.map((a) => (
              <option key={a.session} value={a.session}>
                {a.source} · {a.state} · {a.session.slice(0, 12)}
              </option>
            ))}
          </select>
        </label>
      </div>
      {last ? (
        <div className="evidence-grid">
          <section className="panel">
            <Head icon={<ShieldCheck />} label="Release verification" />
            <div className="pad">
              <span className={"pill " + (last.eligible ? "good" : "")}>
                {last.state}
              </span>
              <Rows
                items={[
                  ["Session", id],
                  ["Episode", last.episode],
                  ["Source", last.source],
                  ["Game outcome", ending(last.ending)],
                  ["Verification", last.verified ? "Verified" : "Unverified"],
                  ["Eligible", last.eligible ? "Yes" : "No"],
                  ["Release count", last.release_count],
                  ["Sanitized key ID", last.key_id || "None"],
                  ["Decision reason", last.reason || "Pending"],
                ]}
              />
            </div>
          </section>
          <section className="panel">
            <Head icon={<Layers3 />} label="Audit timeline" />
            <ol className="journal">
              {rows.map((r) => (
                <li key={r.state}>
                  <span>{r.state}</span>
                  <small>
                    {new Date(r.utc).toLocaleTimeString()} ·{" "}
                    {r.reason || r.source}
                  </small>
                </li>
              ))}
            </ol>
          </section>
        </div>
      ) : (
        <p>Awaiting a session record.</p>
      )}
    </>
  );
}
function System({
  health: h,
  packet,
  connected,
  schema,
  readiness,
}: {
  health?: Health;
  packet: Packet;
  connected: boolean;
  schema?: number;
  readiness?: string;
}) {
  const latency =
    packet.events
      .flatMap((e) => (e.frame?.latency == null ? [] : [e.frame.latency]))
      .at(-1) ?? h?.last_request_seconds;
  return (
    <div className="evidence-grid">
      <section className="panel">
        <Head icon={<CircuitBoard />} label="Inference runtime" />
        <div className="pad">
          <Rows
            items={[
              ["Runtime", h?.runtime ? "llama.cpp installed" : "Unavailable"],
              [
                "Inference server",
                h?.loaded ? "Loaded in this process" : "Idle / on demand",
              ],
              ["Model", h?.model],
              ["Installed", h?.installed ? "Yes" : "No"],
              ["Expected SHA-256", h?.digest],
              [
                "Digest verified this run",
                h?.digest_verified ? "Yes" : "Pending model load",
              ],
              ["Context", h?.context],
              ["Memory policy", h?.memory_policy],
              [
                "Last request",
                latency == null
                  ? "Unavailable"
                  : (1000 * latency).toFixed(1) + " ms",
              ],
            ]}
          />
        </div>
      </section>
      <section className="panel">
        <Head icon={<Activity />} label="Local services" />
        <div className="pad">
          <Rows
            items={[
              ["Backend health", readiness],
              ["SQLite schema", schema],
              ["WebSocket", connected ? "Connected" : "Reconnecting"],
              [
                "Active session",
                packet.phase === "ended" || !packet.id ? "Idle" : packet.id,
              ],
              ["Session phase", title(packet.phase)],
              [
                "Backend peak RSS",
                h
                  ? (h.backend_peak_rss_bytes / 1048576).toFixed(1) + " MiB"
                  : "Unavailable",
              ],
              [
                "Current model RSS",
                h?.model_rss_bytes == null
                  ? "Unavailable"
                  : (h.model_rss_bytes / 1048576).toFixed(1) + " MiB",
              ],
              ["Recent errors", h?.errors.join(" · ") || "None reported"],
            ]}
          />
          <p>
            Backend peak RSS is the high-water mark for this backend process.
          </p>
        </div>
      </section>
    </div>
  );
}
createRoot(document.getElementById("root")!).render(<Dashboard />);
