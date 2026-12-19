import { useLayoutEffect, useRef } from "react";

/** Paint the floor seams at a fixed geometry scale; the SVG viewport handles camera scaling. */
export function Floor({ cols, rows }: { cols: number; rows: number }) {
  const ref = useRef<HTMLCanvasElement>(null);
  useLayoutEffect(() => {
    const ctx = ref.current?.getContext("2d");
    if (!ctx) return;
    ctx.setTransform(2, 0, 0, 2, 0, 0);
    ctx.fillStyle = "#192f38";
    ctx.fillRect(0, 0, cols * 40, rows * 40);
    for (let y = 0; y < rows; y++)
      for (let x = 0; x < cols; x++) {
        ctx.save();
        ctx.translate(x * 40, y * 40);
        ctx.strokeStyle = "#35515a";
        ctx.beginPath();
        ctx.moveTo(1, 39);
        ctx.lineTo(1, 1);
        ctx.lineTo(39, 1);
        ctx.moveTo(5, 34);
        ctx.lineTo(9, 34);
        ctx.moveTo(30, 6);
        ctx.lineTo(34, 6);
        ctx.stroke();
        ctx.strokeStyle = "#34464d";
        ctx.beginPath();
        ctx.moveTo(16, 19);
        ctx.lineTo(22, 19);
        ctx.moveTo(19, 16);
        ctx.lineTo(19, 22);
        ctx.stroke();
        ctx.restore();
      }
  }, [cols, rows]);
  return (
    <foreignObject width={cols * 40} height={rows * 40}>
      <canvas
        ref={ref}
        width={cols * 80}
        height={rows * 80}
        style={{ width: cols * 40, height: rows * 40 }}
      />
    </foreignObject>
  );
}
