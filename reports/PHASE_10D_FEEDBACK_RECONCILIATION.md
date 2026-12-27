# Phase 10D feedback reconciliation

The archived runner collected its condition field before applying the Phase 10C public prompt transform. That left all 644 frame display fields null, even when the saved request contained a delivered value. The Phase 10D correction validates the actual request and serves a new immutable schema. It distinguishes explicit zero, unavailable, neutral omission and truthful fallback. The raw request hash covers the canonical saved system and user messages. Phase 10C did not capture request timestamps, so their reconstructed timestamps are missing.

All 644 archived requests are represented in outputs/phase-10d/feedback/phase10c-reconciled.json. No original trace changed. New reports consume canonical request-derived exposure. The historical controller remains unchanged for reproducibility.
