# Phase 10E figure atlas and visual review

All 84 original CSVs regenerated exactly. Historical PNG and SVG bytes were retained. The atlas includes 27 derived sets. Each PNG was inspected at readable resolution, and Chrome rendered each SVG for comparison with the PNG. The manifest links the original source and denominators.

| Historical figure | Observed defect | Versioned correction |
|---|---|---|
| 5 | Legend overlays bars in the historical rendition | C13 |
| 16 | The horizontal units are unlabeled and absent bins are interpolated | C15 |
| 33 | The decision axis is unlabeled and absent bins are interpolated | C16 |
| 34 | The decision axis is unlabeled and absent bins are interpolated | C17 |
| 38 | Lower and upper limits are encoded as four standalone bars | C20 |
| 40 | A zero-width bar is visually ambiguous | C09 |
| 51 | The decision axis is unlabeled and absent bins are interpolated | C18 |
| 52 | The gameplay-action axis is unlabeled and absent bins are interpolated | C19 |
| 66 | Bounds are shown as separate bars; interpret as an interval, not three effects | C10 |
| 69 | Origin handling needs a threshold-by-threshold check | C11 |
| 70 | Missing displayed origin in the original ROC rendering | C12 |


The historical archive remains unchanged. The derived namespace draws zero estimates, interval bounds, and threshold endpoints explicitly. Visual and render-comparison records are tied to actual file digests.

[Evidence](../outputs/phase-10e/final/completion/figures/manifest.json) · Run `make phase10e-closure-all` from the repository checkout.
