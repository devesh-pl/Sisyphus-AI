# Phase 10D data dictionary

Feedback rows have schema version, experiment and episode IDs, topology, model, game, policy, decision and attempt. truthful_progress is computed from the observed milestone state. displayed_progress is null for unavailable, while a displayed number zero remains an observed delivery. Eligibility and altered/delivered flags retain truthful fallbacks. The hash binds the saved system and user message pair. Older traces have no decision-level timestamp.

Enrollment stores terminal events, assigned budgets, game, topology, policy, objective, action sequence and measured request costs. E0–E3 indicate legal voluntary departures, E4 victory, E5 budget exhaustion, E6 technical interruption and E7 other. Prospective rows contain only observations available at the decision boundary and the actual recent model context. Their join ID identifies the trace but is outside the training vector. The solver export is evaluator-only. All records are exploratory.
