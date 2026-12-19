import assert from "node:assert/strict";
import test from "node:test";
import { merge, initial } from "../src/lab.ts";
const first = {
  ...initial,
  epoch: "a",
  id: "one",
  events: [{ seq: 1 }],
  cursor: 1,
};
test("duplicate deliveries are idempotent", () => {
  const p = merge(initial, first);
  assert.deepEqual(merge(p, { ...first, reset: false }).events, [{ seq: 1 }]);
});
test("a sequence gap forces resynchronization", () => {
  assert.throws(
    () =>
      merge(first, { ...first, reset: false, cursor: 3, events: [{ seq: 3 }] }),
    /Missing event/,
  );
});
test("a backend restart clears stale frames", () => {
  const fresh = merge(first, { ...initial, epoch: "new", reset: false });
  assert.equal(fresh.events.length, 0);
  assert.equal(fresh.id, "");
});
test("a replacement session starts with its own sequence", () => {
  const p = merge(first, {
    ...first,
    id: "two",
    reset: true,
    events: [{ seq: 1, type: "start" }],
  });
  assert.equal(p.events.length, 1);
  assert.equal(p.events[0].type, "start");
});
