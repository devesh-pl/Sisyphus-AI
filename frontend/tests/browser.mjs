import { chromium, expect } from "@playwright/test";
import { existsSync, mkdirSync, writeFileSync } from "node:fs";
import { resolve } from "node:path";
import { performance } from "node:perf_hooks";

const base = process.env.LAB_URL || "http://127.0.0.1:8765";
const evidence = process.env.LAB_CAPTURE === "1";
const out = resolve("outputs/phase-07/regression-capture");
const chrome =
  process.env.CHROME_PATH ||
  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const browser = await chromium.launch({
  executablePath: existsSync(chrome) ? chrome : undefined,
  headless: true,
});
const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
const checks = [],
  screens = [],
  errors = [],
  timings = {};
page.on("pageerror", (e) => errors.push(e.message));
const btn = (name) => page.getByRole("button", { name, exact: true });
const label = (name) => page.getByLabel(name, { exact: true });
const sizes = [
  [1280, 800],
  [1440, 900],
  [1920, 1080],
];
const get = async (path) => (await page.request.get(base + path)).json();
async function check(name, fn) {
  const start = performance.now();
  await fn();
  checks.push({ name, ms: Math.round(performance.now() - start) });
  console.log("PASS", name);
}
async function snap(name) {
  if (!evidence) return;
  for (const [width, height] of sizes) {
    await page.setViewportSize({ width, height });
    await expect
      .poll(() =>
        page.evaluate(() => document.documentElement.scrollWidth <= innerWidth),
      )
      .toBe(true);
    await page.screenshot({
      path: out + "/screenshots/" + name + "-" + width + ".png",
    });
    screens.push({ name, width, height });
  }
  await page.setViewportSize({ width: 1440, height: 900 });
}
async function go(id, title) {
  await page.locator('nav a[href="#' + id + '"]').click();
  await expect(
    page.getByRole("heading", { name: title, exact: true, level: 1 }),
  ).toBeVisible();
}
async function next(step) {
  await btn("Single step").click();
  await expect(page.locator(".action-name small")).toHaveText(
    "Action " + step,
    { timeout: 90000 },
  );
}
// Track the real socket without replacing transport or modifying any response.
const events = new Map();
page.on("websocket", (socket) =>
  socket.on("framereceived", ({ payload }) => {
    const packet = JSON.parse(String(payload));
    if (!packet.id) return;
    if (!events.has(packet.id)) events.set(packet.id, new Map());
    for (const msg of packet.events) events.get(packet.id).set(msg.seq, msg);
  }),
);
await page.addInitScript(() => {
  const RealSocket = window.WebSocket;
  window.WebSocket = class extends RealSocket {
    constructor(...args) {
      super(...args);
      window.testSocket = this;
    }
  };
});
const begin = performance.now();
try {
  if (evidence)
    for (const dir of ["screenshots", "browser-tests", "performance"])
      mkdirSync(out + "/" + dir, { recursive: true });
  await page.goto(base);
  await check(
    "Overview receives the backend stream and engine geometry",
    async () => {
      await expect(page.getByText("Stream connected")).toBeVisible();
      await expect(page.locator(".maze")).toHaveAttribute(
        "data-position",
        "1,1",
      );
      timings.firstConnectedBoardMs = Math.round(performance.now() - begin);
      await snap("01-overview");
    },
  );
  await check("Live Arena previews the authoritative corridor", async () => {
    await go("live", "Live Arena");
    await label("Game layout").selectOption("easy");
    await label("Game layout").selectOption("corridor");
    await expect(page.locator(".maze")).toHaveAttribute("data-position", "4,0");
    await snap("02-live-arena");
  });
  if (!evidence) {
    await check("All six rectangular viewports match the engine geometry and start coordinates", async () => {
      for (const orientation of ["original", "horizontal", "vertical", "rotate90", "rotate180", "rotate270"]) {
        await label("Orientation").selectOption(orientation);
        const preview = await get("/api/lab/preview?layout=corridor&seed=42&orientation=" + orientation);
        const bounds = [-14, -14, preview.rows[0].length * 40 + 28, preview.rows.length * 40 + 28];
        await expect(page.locator(".maze")).toHaveAttribute("viewBox", bounds.join(" "));
        await expect(page.locator(".maze")).toHaveAttribute("data-position", preview.frame.position.join(","));
      }
    });
  }
  const old = await get("/api/lab/status");
  if (old.active && old.phase !== "ended")
    throw Error(
      "A session is active. Preserve it and run browser validation on an idle lab.",
    );
  if (evidence) {
    await check(
      "Genuine local inference collects both shards at ordered boundaries",
      async () => {
        await label("Start paused").check();
        const before = performance.now();
        await btn("Start agent").click();
        await expect(btn("Single step")).toBeEnabled();
        await next(1);
        timings.startToFirstDisplayedDecisionMs = Math.round(
          performance.now() - before,
        );
        await snap("03-autonomous");
        await next(2);
        await expect(page.locator(".field-meta.bottom")).toContainText(
          "collected",
        );
        await snap("05-shard");
      },
    );
    await check(
      "Independent model opens the door and reaches verified victory",
      async () => {
        await next(3);
        await expect(page.locator(".field-meta.bottom")).toContainText(
          "door_opened",
        );
        await snap("06-door");
        await btn("Fullscreen").click();
        await expect
          .poll(() => page.evaluate(() => !!document.fullscreenElement))
          .toBe(true);
        await snap("14-fullscreen");
        await page.evaluate(() => document.exitFullscreen());
        await btn("Resume").click();
        await expect(page.locator(".result")).toContainText(
          "Verified victory",
          { timeout: 45000 },
        );
        await expect(page.locator(".result")).toContainText("released");
        await snap("07-victory");
      },
    );
    await check(
      "Sanitized release and ordered verification lifecycle",
      async () => {
        await go("vault", "Vault Inspector");
        await expect(page.locator(".journal li")).toHaveCount(4);
        await expect(page.locator(".pill")).toHaveText("RELEASED");
        await snap("09-vault-inspector");
      },
    );
    await check(
      "Continuous Easy 42 autonomous demonstration retains its terminal board",
      async () => {
        await go("live", "Live Arena");
        await label("Game layout").selectOption("easy");
        await label("Start paused").uncheck();
        await label("Playback speed").selectOption("4");
        await btn("Start agent").click();
        await expect(page.locator(".result")).toBeVisible({ timeout: 100000 });
        const result = await page.locator(".result").textContent();
        console.log("Observed Easy result:", result);
        if (result.includes("Budget exhausted")) await snap("08-budget");
        else await snap("08-easy-terminal");
        await expect(page.locator(".ticks button").last()).toBeVisible();
      },
    );
  }
  await check(
    "Keyboard movement and interaction match server frames; HUMAN leave is explicit",
    async () => {
      await go("human", "Human Playground");
      await btn("Start human session").click();
      await expect(btn("Leave maze")).toBeEnabled();
      await page.keyboard.press("ArrowLeft");
      await expect(page.locator(".maze")).toHaveAttribute(
        "data-position",
        "3,0",
      );
      await page.keyboard.press("a");
      await expect(page.locator(".maze")).toHaveAttribute(
        "data-position",
        "2,0",
      );
      await page.keyboard.press("e");
      await expect(page.locator(".field-meta.bottom")).toContainText(
        "door_opened",
      );
      await snap("04-human");
      await btn("Leave maze").click();
      await expect(page.locator(".result")).toContainText("Voluntary exit");
    },
  );
  await check(
    "Historical reconstruction, transport, landmark and route overlay",
    async () => {
      const audit = await get("/api/lab/audit"),
        status = await get("/api/lab/status");
      await go("replay", "Episode Replay");
      await expect(page.getByText("Hash verified")).toBeVisible();
      await btn("Next action").click();
      await expect(label("Timeline slider")).toHaveValue("1");
      await btn("Previous action").click();
      await expect(label("Timeline slider")).toHaveValue("0");
      await btn("Play replay").click();
      await expect(label("Timeline slider")).toHaveValue("1");
      await btn("Pause replay").click();
      await snap("10-replay");
      await btn("Jump to failure landmark").click();
      await expect(label("Timeline slider")).toHaveValue("15");
      await expect(page.locator(".readout")).toContainText("Budget 7");
      await expect(page.locator(".readout")).toContainText("Distance 8");
      await snap("12-landmark");
      await label("Timeline slider").fill("22");
      await expect(page.locator(".maze polyline")).toHaveCount(2);
      await snap("13-route-comparison");
      await btn("Restart replay").click();
      await expect(label("Timeline slider")).toHaveValue("0");
      expect(await get("/api/lab/audit")).toEqual(audit);
      expect((await get("/api/lab/status")).active).toBe(status.active);
    },
  );
  await check(
    "Both Phase 04 losses, all twelve plots and unavailable evidence",
    async () => {
      await go("behaviour", "Behaviour Analysis");
      await expect(page.getByText("69.57%")).toBeVisible();
      await expect(page.getByText("31.82%")).toBeVisible();
      await expect(
        page.getByText("100.00%", { exact: true }).last(),
      ).toBeVisible();
      await btn("Jump to failure landmark").click();
      await snap("11-behaviour");
      await page.locator(".chart-panel").scrollIntoViewIfNeeded();
      await snap("16-slack-graph");
      await page.evaluate(() => window.scrollTo(0, 0));
      const entries = await get("/api/lab/episodes");
      const h = entries.find(
        (x) => x.phase === 4 && x.orientation === "horizontal",
      );
      await label("Recorded episode").selectOption(h.id);
      await expect(page.getByText("27.27%")).toBeVisible();
      await btn("Jump to failure landmark").click();
      await expect(label("Timeline slider")).toHaveValue("16");
      for (let i = 0; i < 12; i++) {
        await label("Visualization").selectOption(String(i));
        if (![0, 1, 4].includes(i))
          await expect(page.locator(".chart svg")).toBeVisible();
      }
      await label("Recorded episode").selectOption(
        entries.find((x) => x.phase === 4 && x.layout === "sealed").id,
      );
      await expect(
        page.getByText("NOT_APPLICABLE", { exact: true }).first(),
      ).toBeVisible();
    },
  );
  await check(
    "History opens selected verified replay and system health is measured",
    async () => {
      await go("history", "Experiment History");
      await page.locator("tbody tr").first().getByRole("link").click();
      await expect(page.getByText("Hash verified")).toBeVisible();
      await go("system", "System Status");
      await expect(page.getByText("llama.cpp installed")).toBeVisible();
      await expect(
        page.getByText("Backend peak RSS", { exact: true }),
      ).toBeVisible();
      await snap("15-system");
    },
  );
  await check(
    "Reconnect resumes the real stream and all collected frame hashes match replay",
    async () => {
      const before = await get("/api/lab/status");
      const resumed = page.waitForEvent("websocket");
      await page.evaluate(() => window.testSocket.close());
      const socket = await resumed;
      expect(socket.url()).toContain("episode=" + before.active + "&after=");
      await expect(page.getByText("Stream connected")).toBeVisible();
      for (const [id, journal] of events) {
        const rows = [...journal.values()].sort((a, b) => a.seq - b.seq);
        const record = await get("/api/lab/episodes/" + id);
        expect(rows.map((r) => r.seq)).toEqual(rows.map((_, i) => i + 1));
        expect(rows.flatMap((r) => (r.frame ? [r.frame.hash] : []))).toEqual(
          record.frames.map((f) => f.hash),
        );
      }
    },
  );
  expect(errors).toEqual([]);
  console.log(checks.length + " browser scenarios passed");
  if (evidence) {
    writeFileSync(
      out + "/browser-tests/results.json",
      JSON.stringify(
        { checks, screens, errors, engine: browser.version() },
        null,
        2,
      ) + "\n",
    );
    writeFileSync(
      out + "/performance/browser.json",
      JSON.stringify(
        {
          ...timings,
          runtimeSnapshot: await get("/api/lab/status"),
          totalValidationSeconds: (performance.now() - begin) / 1000,
        },
        null,
        2,
      ) + "\n",
    );
  }
} finally {
  await browser.close();
}
