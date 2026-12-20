"""CLI for verified import, logical rebuild comparison, export and descriptive summaries."""

import argparse
import csv
import hashlib
import json
import sqlite3
import subprocess
import tempfile
from collections import Counter, defaultdict
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from backend.config import ROOT, Settings
from research.archive import (
    OUT,
    PRIV,
    VERSION,
    discover,
    encode,
    digest,
    import_archive,
)
from research.designs import conditions, split
from research.observable import ALLOW, validate
from research.targets import TASKS, HORIZONS

EXPORTS = {
    "episodes": "dataset-inventory",
    "observable_features": "observable-features",
    "solver_evaluations": "privileged-evaluation",
    "prediction_targets": "prediction-targets",
    "failure_events": "failure-events",
    "alternative_actions": "counterfactual-actions",
}


def save(name, value):
    """Atomically replace one generated JSON artifact."""
    p = OUT / name
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n")
    tmp.replace(p)


def rows(db, table):
    """Stable primary-key ordering and flattening of structured record payloads."""
    keys = [r[1] for r in db.execute(f"PRAGMA table_info({table})") if r[5]]
    for row in db.execute(f"SELECT * FROM {table} ORDER BY " + ",".join(keys)):
        r = dict(row)
        if "data" in r:
            r.update(json.loads(r.pop("data")))
        yield r


def snapshot(db):
    """Fingerprint every research table including links, attempts and resource timing."""
    names = [
        r[0]
        for r in db.execute(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
        )
        if r[0] != "schema_history" and not r[0].startswith("sqlite_")
    ]
    result = {}
    for table in names:
        data = list(rows(db, table))
        result[table] = dict(rows=len(data), digest=digest(data))
    return result


def integrity(db):
    """Verify constraints and one-to-one count relationships even after a successful import."""
    if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok" or list(
        db.execute("PRAGMA foreign_key_check")
    ):
        raise ValueError("SQLite integrity check failed")
    for r in rows(db, "episodes"):
        for table, key, offset in [
            ("observations", "actions", 1),
            ("transitions", "actions", 0),
            ("decision_attempts", "calls", 0),
        ]:
            if (
                db.execute(
                    f"SELECT count(*) FROM {table} WHERE episode=?", (r["id"],)
                ).fetchone()[0]
                != r[key] + offset
            ):
                raise ValueError(f"{table} count mismatch for {r['id']}")
    if list(db.execute("SELECT path FROM validation_results WHERE status!='verified'")):
        raise ValueError("Quarantined sources must be reviewed")


def ensure_import(path):
    bad = import_archive(path)
    if bad:
        save("database-validation/quarantine.json", bad)
        raise ValueError(f"Archive validation failed: {bad}")


def verify(path, db):
    """Compare two imports and a clean independent replay in a disposable database."""
    from research.historical import audit

    audit(db, publish=save)
    first = snapshot(db)
    ensure_import(path)
    integrity(db)
    if first != snapshot(db):
        raise ValueError("Second import changed the database")
    with tempfile.TemporaryDirectory() as temp:
        dest = Path(temp) / "rebuild.sqlite3"
        ensure_import(dest)
        with closing(sqlite3.connect(dest)) as fresh:
            fresh.row_factory = sqlite3.Row
            if first != snapshot(fresh):
                raise ValueError("Fresh replay differs from imported data")
    save(
        "database-validation/checks.json",
        dict(
            integrity="ok",
            foreign_key_violations=0,
            idempotent=True,
            fresh_replay_equal=True,
            tables=first,
        ),
    )
    save(
        "replay-validation/episodes.json",
        [
            dict(
                episode=r["episode"],
                hashes=r["hashes"],
                actions=r["actions"],
                calls=r["calls"],
            )
            for r in rows(db, "replay_records")
        ],
    )


def tabulate(db):
    """Engineering outcome availability; count families separately from repeated boundaries."""
    episodes = list(rows(db, "episodes"))
    by_id = {r["id"]: r for r in episodes}
    targets = list(rows(db, "prediction_targets"))
    balance = []
    for source in sorted({r["source"] for r in episodes}):
        for target in TASKS:
            for h in HORIZONS:
                obs = [
                    r
                    for r in targets
                    if by_id[r["episode"]]["source"] == source
                    and r["target"] == target
                    and r["horizon"] == h
                ]
                counts = Counter(r["status"] for r in obs)
                eligible = [r for r in obs if r["eligible"]]
                units = {by_id[r["episode"]]["family"] for r in eligible}
                pos_units = {
                    by_id[r["episode"]]["family"] for r in obs if r["value"] == 1
                }
                neg = counts["negative"] + counts["competing"]
                status = (
                    "NOT_APPLICABLE"
                    if not eligible
                    else "INSUFFICIENT_VARIATION"
                    if not counts["positive"] or not neg
                    else "INSUFFICIENT_SAMPLE"
                )
                balance.append(
                    dict(
                        source=source,
                        target=target,
                        horizon=h,
                        status=status,
                        positive=counts["positive"],
                        negative=counts["negative"],
                        competing=counts["competing"],
                        censored=counts["censored"],
                        unknown=counts["unknown"],
                        ineligible=counts["ineligible"],
                        already=counts["already_occurred"],
                        eligible=len(eligible),
                        episodes=len({r["episode"] for r in eligible}),
                        layout_families=len(units),
                        positive_families=len(pos_units),
                    )
                )
    return episodes, balance


def export(db):
    """Write all formats from the same rows. Regenerated large tables stay local."""
    import pyarrow as pa
    import pyarrow.parquet as pq

    inventory = {}
    for table, folder in EXPORTS.items():
        data = list(rows(db, table))
        if table == "observable_features":
            for r in data:
                validate(
                    {k: v for k, v in r.items() if k not in ("episode", "boundary")}
                )
        if not data:
            raise ValueError("Unexpected empty table " + table)
        directory = OUT / folder
        directory.mkdir(parents=True, exist_ok=True)
        # Lists and nested counterfactual payloads are canonical JSON in tabular formats.
        flat = [
            {k: encode(v) if isinstance(v, (list, dict)) else v for k, v in r.items()}
            for r in data
        ]
        if table == "solver_evaluations":
            for r in flat:
                for k in ("pip", "npip", "rbu"):
                    value = r[k]
                    r[k + "_status"] = value if isinstance(value, str) else "OBSERVED"
                    r[k] = None if isinstance(value, str) else value
        with (directory / "rows.csv").open("w", newline="") as f:
            writer = csv.DictWriter(
                f, fieldnames=sorted(set().union(*(r.keys() for r in flat)))
            )
            writer.writeheader()
            writer.writerows(flat)
        (directory / "rows.jsonl").write_text("".join(encode(r) + "\n" for r in data))
        keys = sorted(set().union(*(r.keys() for r in flat)))
        array = pa.Table.from_pylist([{k: r.get(k) for k in keys} for r in flat])
        pq.write_table(array, directory / "rows.parquet")
        if pq.read_table(directory / "rows.parquet").num_rows != len(data):
            raise ValueError("Parquet row mismatch")
        inventory[table] = dict(
            rows=len(data),
            digest=digest(data),
            missing={k: sum(r.get(k) is None for r in data) for k in keys},
        )
        save(
            folder + "/schema.json", dict(table=table, columns=keys, **inventory[table])
        )
    episodes, balance = tabulate(db)
    save("manifests/observable-allowlist.json", ALLOW)
    save("manifests/privileged-allowlist.json", PRIV)
    save("manifests/conditions.json", conditions())
    save("class-balance/target-horizons.json", balance)
    geometries = {
        r["id"]: json.loads(r["rows_json"])
        for r in db.execute("SELECT id,rows_json FROM layouts")
    }
    for e in episodes:
        # Match wall/floor geometry across mechanics and all orientations as a conservative guard.
        board = tuple(
            "".join("#" if c == "#" else "." for c in row)
            for row in geometries[e["geometry"]]
        )
        orbit = []
        for _ in range(4):
            orbit.extend([board, tuple(s[::-1] for s in board)])
            board = tuple("".join(chars) for chars in zip(*board[::-1]))
        e["topology"] = digest(min(orbit))
        hashes = [
            r[0]
            for r in db.execute(
                "SELECT state_hash FROM observations WHERE episode=?", (e["id"],)
            )
        ]
        e["snapshot"] = hashes + ([e["snapshot"]] if e["snapshot"] else [])
    folds = [split(episodes, "game", g) for g in ("puzzle", "dungeon", "vault")]
    for fold in folds:
        save("leakage-checks/holdout-" + fold["held"] + ".json", fold)
    save(
        "leakage-checks/validation.json",
        [{k: v for k, v in f.items() if k != "membership"} for f in folds],
    )
    from research.readiness import summarize

    summarize(db, episodes, balance, folds)
    sources = {r["episode"]: r["source_files"] for r in rows(db, "replay_records")}
    save("manifests/source-checksums.json", sources)
    files = [
        Path(__file__),
        *(ROOT / "research").glob("*.py"),
        ROOT / "backend/research_schema.py",
        ROOT / "backend/lab_archive.py",
    ]
    software = {
        str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(set(files))
    }
    manifest = dict(
        schema_version=2,
        dataset_version=VERSION,
        exported_at=datetime.now(timezone.utc).isoformat(),
        source_tree_base=subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip(),
        exporter_files=software,
        tables=inventory,
        episodes=len(episodes),
        confirmatory_eligible=0,
        inclusion="Verified three-game engineering archive in phases 04–08",
        exclusions="Navigation qualification, solver fixtures, replay-only views and scripted actors for autonomous analyses",
        fingerprint=digest([inventory, sources, software]),
    )
    save("manifests/dataset.json", manifest)
    return manifest


def main():
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument(
        "command", choices=("import", "validate", "export", "summary", "graphs")
    )
    global OUT
    import os
    command = arg.parse_args().command
    if command=="validate" and os.environ.get("SISYPHUS_VALIDATION_OUTPUT"):
        OUT=Path(os.environ["SISYPHUS_VALIDATION_OUTPUT"])
    path = Settings.from_env().database
    ensure_import(path)
    with closing(sqlite3.connect(path)) as db:
        db.row_factory = sqlite3.Row
        integrity(db)
        if command == "validate":
            verify(path, db)
        elif command == "export":
            print(export(db)["fingerprint"])
        elif command == "graphs":
            from research.dataset_figures import generate

            generate(db)
        print(
            {
                t: db.execute(f"SELECT count(*) FROM {t}").fetchone()[0]
                for t in (
                    "episodes",
                    "transitions",
                    "observations",
                    "decision_attempts",
                    "prediction_targets",
                )
            }
        )


if __name__ == "__main__":
    main()
