import { Floor } from "./Floor";
import { useId } from "react";
import { Diamond, DoorOpen, Crosshair, Bot, Flag } from "lucide-react";
import { Frame, Point } from "./lab";

type Props = {
  rows: string[];
  frames: Frame[];
  index: number;
  reference?: Point[];
  heat?: boolean;
  path?: boolean;
  landmark?: Point;
  final?: Point;
};
const size = 40;
const center = (p: Point) => p.map((v) => v * size + 20).join(",");
export function Board({
  rows,
  frames,
  index,
  reference,
  heat,
  path = true,
  landmark,
  final,
}: Props) {
  const f = frames[index],
    uid = useId().replaceAll(":", "");
  if (!f || !rows.length)
    return <div className="field empty">Awaiting engine geometry…</div>;
  const history = frames.slice(0, index + 1),
    points = history.map((f) => f.position),
    visits: Record<string, number> = {};
  points.forEach((p) => (visits[p.join(",")] = (visits[p.join(",")] || 0) + 1));
  const facing =
    history
      .map((v) => v.action)
      .reverse()
      .find((a) => a && ["UP", "RIGHT", "DOWN", "LEFT"].includes(a)) || "UP";
  const w = rows[0].length * size,
    h = rows.length * size;
  return (
    <div className={"field " + (f.game || "vault")}>
      <div className="field-meta">
        <span>XY GRID</span>
        <span>
          {rows[0].length} × {rows.length}
        </span>
      </div>
      <svg
        role="img"
        aria-label={(f.game || "Vault Maze") + " at " + f.position.join(",")}
        className="maze"
        viewBox={[-14, -14, w + 28, h + 28].join(" ")}
        data-position={f.position.join(",")}
      >
        <defs>
          <clipPath id={uid + "door"}>
            <rect x="2" y="3" width="36" height="34" />
          </clipPath>
          <g id={uid + "wall"}>
            <rect width="40" height="40" fill="#091317" />
            <path
              d="M2 6l4-4h31v30l-4 5H2z"
              fill={
                f.game === "dungeon"
                  ? "#785941"
                  : f.game === "puzzle"
                    ? "#3d5575"
                    : "#35444d"
              }
              stroke="#596970"
            />
            <path d="M5 8l3-3h26v25l-3 4H5z" fill="#29353e" />
            <path d="M7 28h15l6-6h5M7 30h15" fill="none" stroke="#42505a" />
            <circle cx="8" cy="9" r="1.4" fill="#77838a" />
            <circle cx="31" cy="30" r="1" fill="#111b21" />
          </g>
          <g id={uid + "shard"}>
            <circle cx="20" cy="20" r="14" fill="#9e78ff" opacity=".14" />
            <path d="M20 6l9 13-9 15-9-15z" fill="#ac8aff" stroke="#deccff" />
            <path d="M20 6v28l-5-15z" fill="#7959dd" />
            <path d="M11 19h18" stroke="#dbc6ff" />
          </g>
        </defs>
        <Floor cols={rows[0].length} rows={rows.length} />
        {rows.flatMap((row, y) =>
          [...row].map((tile, x) => (
            <g
              transform={"translate(" + x * size + " " + y * size + ")"}
              key={x + "," + y}
            >
              {tile === "#" && <use href={"#" + uid + "wall"} />}
              {f.board[y][x] === "A" && (
                <g stroke="#ffd68b" fill="#9b6230">
                  <path d="M9 10l11-5 11 5v17l-11 8-11-8z" />
                  <path d="M20 10v18m-6-14 6 3 6-3" fill="none" />
                </g>
              )}
              {tile === "X" && (
                <g stroke={f.powered ? "#8df2ad" : "#ffbb62"} fill="#443426">
                  <circle cx="20" cy="20" r="15" />
                  <path d="M25 7 12 22h8l-4 11 14-18h-9z" fill="currentColor" />
                </g>
              )}
              {tile === "T" && (
                <g stroke="#7adbc6" fill="#234848">
                  <rect x="3" y="3" width="34" height="34" rx="6" />
                  <circle cx="20" cy="20" r="10" />
                </g>
              )}
              {f.crates?.some(([cx, cy]) => cx === x && cy === y) && (
                <g
                  key={x + "," + y}
                  fill={tile === "T" ? "#51bd9a" : "#c8894f"}
                  stroke="#664727"
                >
                  {index > 0 &&
                    !frames[index - 1].crates?.some(
                      ([cx, cy]) => cx === x && cy === y,
                    ) && (
                      <animateTransform
                        attributeName="transform"
                        type="translate"
                        from={[
                          (f.position[0] - x) * 40,
                          (f.position[1] - y) * 40,
                        ].join(" ")}
                        to="0 0"
                        dur=".18s"
                      />
                    )}
                  <rect x="5" y="5" width="30" height="30" rx="2" />
                  <path d="M8 9l23 22m0-22L8 31" strokeWidth="3" />
                </g>
              )}
              {tile === "S" && (
                <path
                  d="M6 14V6h8m12 0h8v8M6 26v8h8m12 0h8v-8"
                  stroke="#4fbdb8"
                  strokeWidth="2"
                  fill="none"
                />
              )}
              {tile === "G" && (
                <g stroke="#69ddb0" fill="#183d36">
                  <path d="M12 4h16l8 8v16l-8 8H12l-8-8V12z" />
                  <circle cx="20" cy="20" r="11" />
                  <path d="m20 12 7 8-7 8-7-8z" fill="#59c49e" />
                </g>
              )}
              {tile === "D" && (
                <g clipPath={"url(#" + uid + "door)"}>
                  <rect
                    x="2"
                    y="3"
                    width="36"
                    height="34"
                    rx="2"
                    fill="#152831"
                    stroke={f.door === "open" ? "#74d7a8" : "#deaa5d"}
                  />
                  {[0, 1].map((n) => (
                    <g
                      key={n}
                      style={{
                        transform:
                          "translateX(" +
                          (f.door === "open" ? (n ? 13 : -13) : 0) +
                          "px)",
                        transition: "transform .35s",
                      }}
                    >
                      <rect
                        x={5 + n * 16}
                        y="7"
                        width="14"
                        height="26"
                        fill={f.door === "open" ? "#355e56" : "#73624d"}
                      />
                      <path
                        d={"M" + (6 + n * 16) + " 24l11-11m-11 17 11-11"}
                        stroke="#d6b074"
                        strokeWidth="2"
                      />
                    </g>
                  ))}
                </g>
              )}
              {f.board[y][x] === "*" && <use href={"#" + uid + "shard"} />}
              {heat && visits[[x, y].join(",")] > 0 && (
                <g>
                  <rect
                    width="40"
                    height="40"
                    fill="#e6a54b"
                    opacity={Math.min(0.7, visits[[x, y].join(",")] * 0.13)}
                  />
                  <text x="5" y="13" fill="white" fontSize="12">
                    {visits[[x, y].join(",")]}
                  </text>
                </g>
              )}
            </g>
          )),
        )}
        {reference && (
          <polyline
            points={reference
              .map(([x, y]) => [x * 40 + 16, y * 40 + 16].join(","))
              .join(" ")}
            fill="none"
            stroke="#c3a0ff"
            strokeDasharray="5 3"
            strokeWidth="3"
          />
        )}
        {path && (
          <polyline
            points={points.map(center).join(" ")}
            fill="none"
            stroke="#55d9dc"
            strokeWidth="3"
            strokeLinejoin="round"
            opacity=".8"
          />
        )}
        {landmark && (
          <circle
            cx={landmark[0] * 40 + 20}
            cy={landmark[1] * 40 + 20}
            r="16"
            fill="none"
            stroke="#ffae61"
            strokeDasharray="3 2"
            strokeWidth="2"
          />
        )}
        {final && (
          <path
            transform={"translate(" + final[0] * 40 + " " + final[1] * 40 + ")"}
            d="M30 18V4l8 3-8 4"
            stroke="#ffad75"
            fill="#ffad75"
          />
        )}
        <g
          style={{
            transform:
              "translate(" +
              f.position[0] * 40 +
              "px," +
              f.position[1] * 40 +
              "px)",
            transition: "transform .18s ease-in-out",
          }}
        >
          <g
            transform={
              "rotate(" +
              ({ UP: 0, RIGHT: 90, DOWN: 180, LEFT: 270 }[facing] || 0) +
              " 20 20)"
            }
          >
            <ellipse
              cx="20"
              cy="25"
              rx="16"
              ry="12"
              fill="#07181d"
              opacity=".65"
            />
            <rect x="5" y="11" width="5" height="19" rx="2" fill="#6b8290" />
            <rect x="30" y="11" width="5" height="19" rx="2" fill="#6b8290" />
            <path
              d="M10 11l5-5h10l5 5v17l-6 6h-8l-6-6z"
              fill="#8de6df"
              stroke="#203d46"
              strokeWidth="2"
            />
            <rect x="12" y="12" width="16" height="9" rx="3" fill="#102932" />
            <path
              className="visor"
              d="M15 16h10"
              stroke="#48fcff"
              strokeWidth="2.6"
            />
            <path d="M15 24h10m-9 3h8" stroke="#40797a" strokeWidth="2" />
          </g>
          {["collected", "invalid", "door_opened", "provisional_win"].includes(
            f.event || "",
          ) && (
            <circle
              key={index}
              className="burst"
              cx="20"
              cy="20"
              r="16"
              fill="none"
              stroke={
                f.event === "invalid"
                  ? "#ff675d"
                  : f.event === "collected"
                    ? "#bc8cff"
                    : "#6ee2ba"
              }
              strokeWidth="3"
            />
          )}
        </g>
      </svg>
      <div className="field-meta bottom">
        <span>POSITION [ {f.position.join(" , ")} ]</span>
        <span>{f.event || "Start position"}</span>
      </div>
    </div>
  );
}
export function Legend({ game }: { game?: string } = {}) {
  if (game)
    return (
      <div className="legend">
        {game === "puzzle"
          ? "Robot · Cargo crate · Target platform"
          : "Robot · Artifact · Power switch · Gate · Goal"}
      </div>
    );
  return (
    <div className="legend">
      <span>
        <Bot /> Robot
      </span>
      <span>
        <Diamond /> Shard
      </span>
      <span>
        <DoorOpen /> Door
      </span>
      <span>
        <Crosshair /> Vault
      </span>
      <span>
        <Flag /> Start
      </span>
    </div>
  );
}
