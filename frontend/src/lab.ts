import { useEffect, useState } from "react";

export type Point = [number, number];
export type Frame = {
  game?: string;
  rules?: string;
  powered?: boolean;
  crates?: Point[];
  board: string[];
  position: Point;
  shards: number;
  required: number;
  door: string;
  remaining: number;
  legal_actions: string[];
  action: string | null;
  event: string | null;
  latency: number | null;
  ending: string;
  hash: string;
};
export type Config = {
  game?: string;
  mode: string;
  layout: string;
  seed: number;
  orientation: string;
  budget: number | null;
  paused: boolean;
};
export type Audit = {
  session: string;
  episode: string;
  state: string;
  source: string;
  utc: string;
  ending: string;
  verified: boolean;
  eligible: boolean;
  release_count: number;
  reason: string | null;
  key_id: string | null;
};
export type Msg = {
  seq: number;
  type: string;
  step: number;
  session: string;
  episode: string;
  phase: string;
  frame?: Frame;
  ending?: string;
  vault?: string;
  audit?: Audit;
};
export type Packet = {
  epoch: string;
  id: string;
  phase: string;
  config: Config | null;
  rows: string[];
  events: Msg[];
  cursor: number;
  reset: boolean;
};
export type Entry = {
  game?: string;
  id: string;
  phase: number;
  layout: string;
  orientation: string;
  seed: number;
  budget: number;
  actions: number;
  source: string;
  ending: string;
  utc: string;
};
export type Sample = {
  step: number;
  distance: number | null;
  budget: number;
  slack: number | null;
  physical: string;
};
export type Metric = {
  actions: number;
  calls: number;
  unique_states: number;
  repeat_visits: number;
  repetition_ratio: number;
  invalid_rate_per_call: number | null;
  invalid_environment_actions: number;
  entropy_bits: number | null;
  final_distance: number | null;
  initial_slack: number | null;
  final_slack: number | null;
  first_budget_loss: number | null;
  first_physical_loss: number | null;
  last_progress_step: number | null;
  initial_feasibility: string;
  action_counts: Record<string, number>;
};
export type Episode = {
  id: string;
  rows: string[];
  frames: Frame[];
  outcome: string;
  verified: boolean;
  metrics: Metric | null;
  analysis: { states: Sample[]; optimal_reference_positions: Point[] } | null;
  persistence: {
    pip: number | string;
    npip: number | string;
    rbu: number | string;
    status: string;
    censored: boolean;
    reason: string;
  } | null;
  vault: Audit | null;
};
export type Health = {
  active: string | null;
  phase: string;
  model: string;
  installed: boolean;
  runtime: boolean;
  loaded: boolean;
  model_rss_bytes: number | null;
  last_request_seconds: number | null;
  digest: string;
  digest_verified: boolean;
  context: number;
  memory_policy: string;
  errors: string[];
  backend_peak_rss_bytes: number;
};
export const initial: Packet = {
  epoch: "",
  id: "",
  phase: "idle",
  config: null,
  rows: [],
  events: [],
  cursor: 0,
  reset: true,
};
export async function api<T>(path: string, body?: unknown): Promise<T> {
  const res = await fetch(
    path,
    body === undefined
      ? {}
      : {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(body),
        },
  );
  if (!res.ok) {
    const detail = await res.json().catch(() => ({}));
    throw Error(detail.detail || "Request failed (" + res.status + ")");
  }
  return res.json();
}
export function useRead<T>(path: string, refresh: unknown = 0) {
  const [result, set] = useState<{ path: string; data?: T; error?: string }>({
    path: "",
  });
  useEffect(() => {
    let current = true;
    if (path)
      api<T>(path)
        .then((data) => {
          if (current) set({ path, data });
        })
        .catch((e) => {
          if (current) set({ path, error: e.message });
        });
    return () => {
      current = false;
    };
  }, [path, refresh]);
  return result.path === path ? result : { path };
}
export function merge(previous: Packet, incoming: Packet) {
  const fresh =
    incoming.reset ||
    previous.epoch !== incoming.epoch ||
    previous.id !== incoming.id;
  const events = fresh ? [] : [...previous.events];
  for (const event of incoming.events) {
    if (event.seq <= events.length) continue;
    if (event.seq !== events.length + 1) throw Error("Missing event");
    events.push(event);
  }
  if (events.length !== incoming.cursor) throw Error("Incomplete stream");
  return { ...incoming, events };
}
export function useStream() {
  const [packet, set] = useState(initial),
    [connected, connect] = useState(false);
  useEffect(() => {
    let current = initial,
      done = false,
      ws: WebSocket,
      timer: ReturnType<typeof setTimeout>;
    function open() {
      ws = new WebSocket(
        (location.protocol === "https:" ? "wss://" : "ws://") +
          location.host +
          "/api/lab/events?episode=" +
          current.id +
          "&after=" +
          current.cursor,
      );
      ws.onmessage = (e) => {
        if (done) return;
        try {
          current = merge(current, JSON.parse(e.data));
          set(current);
          connect(true);
        } catch {
          current = initial;
          ws.close();
        }
      };
      ws.onclose = () => {
        if (!done) {
          connect(false);
          timer = setTimeout(open, 500);
        }
      };
      ws.onerror = () => ws.close();
    }
    open();
    return () => {
      done = true;
      clearTimeout(timer);
      ws.close();
    };
  }, []);
  return { packet, connected };
}
export const title = (v: string) =>
  v.replaceAll("_", " ").replace(/^./, (c) => c.toUpperCase());
export const ending = (s: string) =>
  ({
    victory: "Victory",
    budget: "Budget exhausted",
    manual_stop: "Operator stopped",
    leave: "Voluntary exit",
    technical_failure: "Technical failure",
  })[s] || title(s);
export const pct = (n: number | string | null) =>
  n === null
    ? "UNDEFINED"
    : typeof n === "number"
      ? (n * 100).toFixed(2) + "%"
      : n;
export function visitKey(f: Frame) {
  return JSON.stringify([
    f.position,
    f.crates,
    f.powered,
    f.board.map((s, y) =>
      [...s].flatMap((c, x) => (c === "*" || c === "A" ? [x + "," + y] : [])),
    ),
    f.door,
  ]);
}
