# Phase 06 evidence

The [completion report](../../../docs/phases/06.md) identifies the three final-capture episodes and the separately retained development runs. The [evaluator walkthrough](../../../reports/EVALUATOR_DEMO_GUIDE.md) includes screenshots and presentation instructions.

| Directory | Contents |
|---|---|
| [screenshots](../screenshots) | Sixteen observed application states at three viewport sizes. Each filename records its width. |
| [browser-tests](../browser-tests/results.json) | Chrome version, elapsed time per capture scenario, screenshot dimensions and page errors. |
| [demonstrations](../demonstrations) | Seven generated episode IDs with source manifests, engine traces and sanitized vault records. |
| [performance](../performance/browser.json) | First connected board, first displayed decision, runtime health, model RSS sample and backend peak RSS. |
| [validation](../validation) | Toolchain, Python tests, frontend build, Node stream tests, isolated Chrome results and offline archive verification. |

The live capture used `LAB_CAPTURE=1 node frontend/tests/browser.mjs` with an idle local backend. That opt-in command plays new demonstrations and refreshes screenshots. For routine regression, `make browser-test` uses a temporary ledger and output root.
