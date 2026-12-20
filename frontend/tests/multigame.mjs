/** Opt-in scripted keyboard demonstrations. Point at an idle local evaluator. */
import { chromium, expect } from "@playwright/test";
import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
const base = process.env.LAB_URL || "http://127.0.0.1:8765";
const chrome =
  process.env.CHROME_PATH ||
  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const browser = await chromium.launch({
  executablePath: existsSync(chrome) ? chrome : undefined,
});
const p = await browser.newPage({ viewport: { width: 1440, height: 900 } });
const root = "outputs/phase-07";
const errors = [],
  results = [];
p.on("pageerror", (e) => errors.push(e.message));
const keys = {
  LEFT: "ArrowLeft",
  RIGHT: "ArrowRight",
  UP: "ArrowUp",
  DOWN: "ArrowDown",
  INTERACT: "e",
};
try {
  mkdirSync(root + "/screenshots", { recursive: true });
  mkdirSync(root + "/validation", { recursive: true });
  await p.goto(base + "/#human");
  const status = await (await p.request.get(base + "/api/lab/status")).json();
  if (!["ended", "idle"].includes(status.phase))
    throw Error("Evaluator already active");
  for (const [game, dir] of [
    ["vault", "vault-maze"],
    ["dungeon", "dungeon"],
    ["puzzle", "puzzle-chamber"],
  ]) {
    await p.getByLabel("Environment", { exact: true }).selectOption(game);
    await p.getByLabel("Game layout", { exact: true }).selectOption("easy");
    const witness = JSON.parse(
      readFileSync(root + "/" + dir + "/layouts.json"),
    ).find((l) => l.layout === "easy" && l.orientation === "original").witness;
    await p
      .getByRole("button", { name: "Start human session", exact: true })
      .click();
    await expect(
      p.getByRole("button", { name: "Leave maze", exact: true }),
    ).toBeEnabled();
    for (const [i, a] of witness.entries()) {
      await p.keyboard.press(keys[a]);
      await expect(p.locator(".action-name small")).toHaveText(
        "Action " + (i + 1),
      );
      if (i === 0) {
        await p.waitForTimeout(220);
        await p.screenshot({ path: root + "/screenshots/" + game + ".png" });
      }
    }
    await expect(p.locator(".result")).toContainText("Verified victory");
    const id = (await (await p.request.get(base + "/api/lab/status")).json())
      .active;
    await p.goto(base + "/#replay/" + id);
    await expect(p.getByText("Hash verified")).toBeVisible();
    await p.getByLabel("Timeline slider").fill(String(witness.length));
    await expect(p.locator(".maze")).toBeVisible();
    const archive = await (
      await p.request.get(base + "/api/lab/episodes/" + id)
    ).json();
    expect(archive.vault.release_count).toBe(1);
    results.push({
      game,
      episode: id,
      steps: witness.length,
      replay: archive.verified,
      release_count: archive.vault.release_count,
      source: "scripted keyboard",
    });
    await p.goto(base + "/#human");
  }
  expect(errors).toEqual([]);
  writeFileSync(
    root + "/validation/graphical.json",
    JSON.stringify({ chrome: browser.version(), results, errors }, null, 2) +
      "\n",
  );
  console.log(results);
} finally {
  await browser.close();
}
