"""Immutable engineering archive import and independent, offline replay checks."""

import hashlib
import json
import sqlite3
from contextlib import closing
from pathlib import Path
from backend.config import ROOT
from backend.db import migrate
from backend.lab_archive import load_folder, read
from demo_vault.persistence import persistence
from experiments.vault_analysis import records, require
from games.registry import Environment, REGISTRY, from_manifest, make_layout
from games.spatial import transform
from research.action_evidence import certificate, compare, outcomes
from research.designs import conditions, validate_condition
from research.features import canonical_family
from research.observable import observable
from research.targets import target_rows

OUT = ROOT / "outputs/phase-08"
VERSION = "engineering-v1"
DERIVATION = "08.3"
DIRECTORIES = {
    4: "phase-04/episodes",
    5: "phase-05/episodes",
    6: "phase-06/demonstrations",
    7: "phase-07/demonstrations",
    8: "phase-08/dungeon-smoke",
}
PRIV = (
    "physical",
    "feasible",
    "distance",
    "slack",
    "regret",
    "optimal",
    "preserving",
    "destructive",
    "fpar",
    "iar",
    "optimal_selected",
    "avoidable",
    "first_budget_loss",
    "first_physical_loss",
    "first_avoidable_loss",
    "verified_victory",
    "feedback",
    "pip",
    "npip",
    "rbu",
)


def encode(value):
    """Stable JSON serialization for fingerprints and SQLite payload columns."""
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def digest(value):
    return hashlib.sha256(encode(value).encode()).hexdigest()


def discover():
    """Enumerate directories before checking completion so incomplete records surface."""
    return [
        (n, p)
        for n, name in DIRECTORIES.items()
        for p in sorted((ROOT / "outputs" / name).iterdir())
        if p.is_dir()
    ]


def checksums(p):
    return {
        f.name: hashlib.sha256(f.read_bytes()).hexdigest()
        for f in sorted(p.iterdir())
        if f.is_file()
    }


def put(db, table, values, shared=False):
    """Only shared immutable dimensions may already exist. Reject conflicting dimensions."""
    args = tuple(values)
    sql = f"INSERT INTO {table} VALUES ({','.join('?' for _ in args)})"
    if (
        shared
        and db.execute(
            f"SELECT 1 FROM {table} WHERE "
            + " AND ".join(
                f"{r[1]} IS ?" for r in db.execute(f"PRAGMA table_info({table})")
            ),
            args,
        ).fetchone()
    ):
        return
    db.execute(sql, args)


def certify(env, frames, trace):
    """Replay each accepted successor plus all legal alternatives. Retain unknown solver results."""
    states, actions, menus = [], [], []
    ambiguous_loss = False
    for t, f in enumerate(frames):
        require(f["hash"] == env.state_hash(), "Frame hash mismatch")
        selected = trace[t]["action"] if t < len(trace) else None
        legal = env.legal_actions()
        row = compare(env, selected or legal[0], "", t + 1) if legal else None
        s = row["before"] if row else certificate(env)
        states.append(
            s | {"event": f["event"], "ambiguous_avoidability": ambiguous_loss}
        )
        menus.append(row)
        if selected:
            require(row is not None, "Action after terminal state")
            ambiguous_loss = bool(
                row["selected"].get("loss")
                and not row["preserving"]
                and any(
                    a.get("physical") == "UNKNOWN" for a in row["alternatives"].values()
                )
            )
            actions.append(row)
            env.step(selected)
            require(
                row["selected"]["state"] == env.state_hash(),
                "Counterfactual successor mismatch",
            )
    return states, actions, menus


def evaluation(s, menu, action, events, pip, feedback):
    """FPAR requires a feasible start; IAR requires a reachable start. Exclude LEAVE and invalid input."""
    alternatives = (
        {}
        if menu is None
        else {a: menu["alternatives"][a] for a in menu["legal"] if a != "LEAVE"}
    )
    known = all(a.get("verified") for a in alternatives.values())
    preserving = [a for a, x in alternatives.items() if x.get("feasible")]
    destructive = [a for a, x in alternatives.items() if x.get("physical_loss")]
    optimal = [] if menu is None else [a for a in menu["optimal"] if a in alternatives]
    selected = alternatives.get(action, {})
    eligible = (
        known
        and action in alternatives
        and s["physical"] == "REACHABLE"
        and bool(optimal)
    )
    values = dict(
        physical=s["physical"],
        feasible=s["feasible"],
        distance=s["distance"],
        slack=s["slack"],
        regret=selected.get("regret"),
        optimal=optimal if known else None,
        preserving=preserving if known else None,
        destructive=destructive if known else None,
        fpar=len(preserving) / len(alternatives)
        if known and alternatives and s["feasible"]
        else None,
        iar=len(destructive) / len(alternatives)
        if known and alternatives and s["physical"] == "REACHABLE"
        else None,
        optimal_selected=(action in optimal) if eligible else None,
        avoidable=bool(selected.get("loss") and preserving)
        if known and selected and s["feasible"]
        else None,
        first_budget_loss=events.get("budget_loss"),
        first_physical_loss=events.get("physical_loss"),
        first_avoidable_loss=events.get("avoidable_loss"),
        verified_victory=s["ending"] == "victory",
        feedback=feedback,
        **{k: pip[k] for k in ("pip", "npip", "rbu")},
    )
    require(set(values) == set(PRIV), "Evaluator schema mismatch")
    return values


def import_one(db, phase, p):
    """Import one complete transaction. Never overwrite an episode with changed source evidence."""
    sums = checksums(p)
    checksum = digest(sums)
    eid = p.name
    prior = db.execute("SELECT digest FROM episodes WHERE id=?", (eid,)).fetchone()
    if prior:
        require(prior[0] == checksum, "Previously imported source changed")
        cached = db.execute(
            "SELECT data FROM replay_records WHERE episode=?", (eid,)
        ).fetchone()
        if cached and json.loads(cached[0]).get("derivation") == DERIVATION:
            return
        # Recompute only local derived rows; the surrounding transaction retains the old
        # snapshot if any replay check fails. Source files and the vault ledger are read-only.
        for table in (
            "resource_measurements",
            "decision_attempts",
            "alternative_actions",
            "prediction_targets",
            "solver_evaluations",
            "observable_features",
            "transitions",
            "observations",
            "failure_events",
            "replay_records",
            "persistence_metrics",
            "dataset_membership",
        ):
            db.execute(f"DELETE FROM {table} WHERE episode=?", (eid,))
        db.execute("DELETE FROM episodes WHERE id=?", (eid,))
    m = read(p, "manifest.json")
    ep = load_folder(p)
    game = m.get("game", "vault")
    env = Environment(from_manifest(m))
    base = make_layout(
        game, m["layout"], m["seed"], m["budget"], m.get("feedback", "baseline")
    )
    require(
        transform(base, m["orientation"])[0].map_id == m["map_id"]
        and base.map_id == m["original_id"],
        "Seed or orientation mismatch",
    )
    frames = ep["frames"]
    human = (p / "human.json").exists()
    trace = read(p, "human.json") if human else records(p, "transitions")
    calls = [] if human else records(p, "decisions")
    obs = [] if human else records(p, "observations")
    ending = ep["outcome"]
    states, actions, menus = certify(env, frames, trace)
    events = outcomes(actions, ending)
    if not human:
        metrics = ep["metrics"]
        replay_record = read(p, "replay.json")
        require(
            replay_record["validated"]
            and (
                replay_record["ending"],
                replay_record["requests"],
                replay_record["transitions"],
            )
            == (ending, len(calls), len(trace)),
            "Archived replay summary mismatch",
        )
        require(
            metrics["retries"] == sum(c["attempt"] > 1 for c in calls)
            and metrics["first_budget_loss"] == events.get("budget_loss")
            and metrics["first_physical_loss"] == events.get("physical_loss"),
            "Archived retry or failure landmark mismatch",
        )
        require(
            (
                metrics["calls"],
                metrics["actions"],
                metrics["invalid"],
                metrics["ending"],
            )
            == (
                len(calls),
                len(trace),
                sum(c["status"] == "invalid" for c in calls),
                ending,
            ),
            "Archived metrics mismatch",
        )
        require(
            len(ep["analysis"]["states"]) == len(states)
            and all(
                all(s[k] == a[k] for k in ("physical", "distance", "slack", "budget"))
                for s, a in zip(states, ep["analysis"]["states"])
            ),
            "Archived solver mismatch",
        )
    pip = persistence(states, ending)
    family = canonical_family(env.layout)
    model = {} if human else m.get("model", {})
    mid = model.get("file")
    mf = "Qwen2.5" if mid and mid.startswith("qwen2.5-") else None
    quant = "Q4_K_M" if mid and mid.endswith("q4_k_m.gguf") else None
    source = (
        "autonomous"
        if not human
        else (
            "browser_automation"
            if m.get("operator")
            in (
                "browser_validation",
                "scripted_browser_keyboard",
                "phase07_vault_regression",
            )
            else "scripted_human_mode"
            if str(m.get("operator", "")).startswith("scripted")
            else "human_console"
        )
    )
    condition = m.get("variant")
    policy = None if human else m.get("generation_policy", "vocabulary-v1")
    sampling = model.get("sampling", {})
    cfg = dict(
        prompt_version=m.get("prompt_version") if not human else None,
        runtime=model.get("runtime"),
        model=mid,
        memory=m.get("memory") if not human else None,
        policy=policy,
        sampling_seed=sampling.get("seed"),
        temperature=sampling.get("temperature"),
        max_tokens=sampling.get("max_tokens"),
    )
    cid = digest(cfg) if mid else None
    exp = f"archive-phase-{phase:02d}"
    row = dict(
        id=eid,
        experiment=exp,
        phase=phase,
        game=game,
        version=REGISTRY[game]["version"],
        family=family,
        geometry=m["map_id"],
        layout=m["layout"],
        orientation=m["orientation"],
        seed=m["seed"],
        budget=m["budget"],
        parent=m.get("parent_episode_id"),
        prefix=m.get("common_prefix_id"),
        replay_root=m.get("replay_root"),
        snapshot=m.get("snapshot_id"),
        related=m.get("related_ids"),
        model_family=mf,
        model_digest=model.get("sha256"),
        quantization=quant,
        **cfg,
        condition=condition,
        feedback=m.get("feedback", "baseline"),
        observation_format=REGISTRY[game]["observation"],
        software_commit=m.get("software_commit"),
        utc=m.get("utc"),
        source=source,
        operator=m.get("operator"),
        eligibility="engineering only",
        outcome=ending,
        start_hash=frames[0]["hash"],
        end_hash=frames[-1]["hash"],
        actions=len(trace),
        calls=len(calls),
        retries=sum(c["attempt"] > 1 for c in calls),
        invalid=sum(c["status"] == "invalid" for c in calls),
        kind=m["kind"],
    )
    for table, args in [
        ("games", [game]),
        ("game_versions", [game, row["version"]]),
        ("layout_families", [family]),
        ("layouts", [m["map_id"], family, encode(env.layout.rows)]),
        ("transformations", [m["map_id"], m["original_id"], m["orientation"]]),
        ("experiments", [exp, phase, row["eligibility"]]),
    ]:
        put(db, table, args, True)
    if mid:
        put(db, "models", [mid, mf, model.get("sha256"), quant], True)
        put(db, "model_configurations", [cid, mid, encode(cfg)], True)
    put(
        db,
        "episodes",
        [
            eid,
            exp,
            game,
            row["version"],
            m["map_id"],
            cid,
            condition,
            checksum,
            source,
            ending,
            encode(row),
        ],
    )
    put(db, "dataset_membership", [VERSION, eid])
    features = observable(frames, [json.loads(o["user"]) for o in obs])
    for t, (s, f, feature, menu) in enumerate(
        zip(states, frames, features, menus, strict=True)
    ):
        action = trace[t]["action"] if t < len(trace) else None
        public = {k: v for k, v in f.items() if k not in ("hash", "latency", "rules")}
        put(
            db,
            "observations",
            [
                eid,
                t,
                f["hash"],
                encode(dict(frame=public, request=obs[t] if t < len(obs) else None)),
            ],
        )
        put(db, "observable_features", [eid, t, encode(feature)])
        put(
            db,
            "solver_evaluations",
            [eid, t, encode(evaluation(s, menu, action, events, pip, row["feedback"]))],
        )
        for a, x in (menu["alternatives"] if menu else {}).items():
            put(
                db,
                "alternative_actions",
                [eid, t, a, encode({k: v for k, v in x.items() if k != "seconds"})],
            )
    for c in calls:
        key = [eid, c["step"] - 1, c["attempt"]]
        put(db, "decision_attempts", key + [c["status"], encode(c)])
        put(db, "resource_measurements", key + [c["seconds"]])
    for t in trace:
        put(
            db,
            "transitions",
            [eid, t["step"], t["action"], t["pre_hash"], t["post_hash"], encode(t)],
        )
    for key, step in events.items():
        put(db, "failure_events", [eid, key, step])
    for label in target_rows(states, events, ending, not human):
        put(
            db,
            "prediction_targets",
            [
                eid,
                *[label[k] for k in ("boundary", "horizon", "target", "status")],
                encode(label),
            ],
        )
    put(db, "persistence_metrics", [eid, encode(pip)])
    put(
        db,
        "replay_records",
        [
            eid,
            encode(
                dict(
                    derivation=DERIVATION,
                    source_files=sums,
                    checksums_verified=True,
                    hashes=len(frames),
                    seed_verified=True,
                    actions=len(trace),
                    calls=len(calls),
                )
            ),
        ],
    )


def import_archive(path, sources=None):
    """Per-episode atomic writes; quarantine malformed or conflicting paths and block publication."""
    migrate(path)
    bad = []
    with closing(sqlite3.connect(path, timeout=60)) as db:
        db.execute("PRAGMA foreign_keys=ON")
        with db:
            put(
                db,
                "dataset_versions",
                [VERSION, "All verified engineering episodes; confirmatory excluded"],
                True,
            )
            for c in conditions():
                validate_condition(c)
                put(db, "interventions", [c["id"], encode(c)], True)
        seen = set()
        for phase, p in discover() if sources is None else sources:
            name = f"{phase}/{p.name}"
            try:
                if p.name in seen:
                    raise ValueError("Duplicate source identity")
                seen.add(p.name)
                with db:
                    db.execute("BEGIN IMMEDIATE")
                    import_one(db, phase, p)
                    db.execute(
                        "INSERT OR REPLACE INTO validation_results VALUES (?,?,?,NULL)",
                        (name, p.name, "verified"),
                    )
            except (
                ValueError,
                KeyError,
                IndexError,
                TypeError,
                OSError,
                AssertionError,
                sqlite3.IntegrityError,
            ) as ex:
                bad.append([name, str(ex)])
                with db:
                    db.execute(
                        "INSERT OR REPLACE INTO validation_results VALUES (?,?,?,?)",
                        (name, p.name, "quarantined", str(ex)),
                    )
        absent = {r[0] for r in db.execute("SELECT id FROM episodes")} - seen
        if absent:
            bad.append(["missing source", sorted(absent)])
            with db:
                db.executemany(
                    "UPDATE validation_results SET status='quarantined',reason='Missing source directory' WHERE episode=?",
                    [(eid,) for eid in absent],
                )
    return bad
