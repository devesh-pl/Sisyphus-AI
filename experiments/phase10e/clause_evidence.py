"""Validate and publish the Phase 10E clause register without touching analytical outputs."""
from collections import Counter
from contextlib import contextmanager
import csv
import fcntl
import hashlib
import io
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

from experiments.phase10e.closeout_verify import read
from experiments.phase10e.completion_claims import select
from experiments.phase10e.completion import ROOT as LIVE_ROOT, STAGES, fresh
from experiments.phase10e.design import ROOT as REPO, digest


def columns(rows):
    return list(dict.fromkeys(key for row in rows for key in row))


def csv_text(rows):
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=columns(rows), lineterminator="\n")
    writer.writeheader()
    writer.writerows({k: json.dumps(v, ensure_ascii=False, separators=(",", ":")) for k,v in row.items()} for row in rows)
    return stream.getvalue()


def projection_hash(values):
    return hashlib.sha256(json.dumps(values, sort_keys=True, ensure_ascii=False, allow_nan=False).encode()).hexdigest()


def source_field_digest(artifact, fields):
    return projection_hash([select(read(artifact), field) for field in fields])


def register_errors(root, rows, expected=None):
    """Report broken originals, exports, selected fields, and clause-specific acceptance."""
    folder = root/"requirements"
    originals = read(root/"v1-archive/clauses.json")
    origins = read(folder/"source-crosswalk.json")
    index = origins["index"]
    receipt = read(folder/"traceability.json")
    errors = []
    identity = ("id","original_requirement","source_document","source_section","parent_gate")
    if [tuple(row.get(k) for k in identity) for row in rows] != [tuple(row[k] for k in identity) for row in originals]:
        errors.append("Original IDs, wording, source or gate differ")
    ids = [row.get("id") for row in rows]
    if len(ids)!=len(set(ids)) or set(ids)!=set(index):
        errors.append("Missing, duplicate or unexpected identifiers")
    counts = dict(Counter(row.get("status") for row in rows))
    if (receipt.get("statuses") != counts or receipt.get("clauses") != len(rows)
            or receipt.get("source_sha256") != origins["source_sha256"]
            or receipt.get("original_sha256") != digest(root/"v1-archive/clauses.json")):
        errors.append("Counts or source lineage disagree")
    export_paths=("clauses.json","clauses.csv")
    if receipt.get("export_sha256")!={path:digest(folder/path) for path in export_paths}:
        errors.append("Export receipt does not identify both files")
    if (folder/"clauses.csv").read_bytes() != csv_text(rows).encode():
        errors.append("CSV does not match JSON register")
    by_id = {row["id"]: row for row in rows}
    audited_stage_sources = {}
    for row in rows:
        identifier = row["id"]
        status = row.get("status")
        if identifier not in index or any(row.get(k)!=v for k,v in index[identifier].items()):
            errors.append(f"{identifier} source crosswalk differs")
        if expected is not None and (identifier not in expected or expected[identifier] != row):
            errors.append(f"{identifier} differs from the clause-specific adjudication")
        if status=="OPEN":
            if not row.get("remaining_limitation") or not row.get("required_corrective_action"):
                errors.append(f"{identifier} lacks a specific outstanding obligation")
        elif status=="CONTEXT":
            if not row.get("classification_rationale"):
                errors.append(f"{identifier} has no scope justification")
        elif status=="DUPLICATE":
            target = by_id.get(row.get("crosswalk"),{})
            if (target.get("status")!="VERIFIED" or target.get("id")==identifier
                    or target.get("original_requirement")!=row.get("original_requirement")
                    or target.get("source_section")!=row.get("source_section")):
                errors.append(f"{identifier} has an unsupported or circular duplicate")
        elif status in ("VERIFIED","AUTHORIZED_DEFERRAL"):
            if status=="AUTHORIZED_DEFERRAL" and (identifier!="S18-002" or row.get("required_artifact")!="requirements/authorship-decision.json"
                    or not row.get("remaining_limitation")):
                errors.append(f"{identifier} has no applicable authorship deferral")
            try:
                artifact = (root/row["required_artifact"]).resolve()
                implementation = (REPO/row["implementation_reference"]).resolve()
                if not (artifact.is_relative_to(root) or artifact.is_relative_to(root.parent/"statistics")):
                    raise ValueError("outside evidence namespace")
                if not implementation.is_relative_to(REPO):
                    raise ValueError("outside implementation namespace")
                if root==LIVE_ROOT and artifact.parent.parent==root and artifact.name=="result.json" and artifact.parent.name in STAGES:
                    if artifact not in audited_stage_sources:
                        audited_stage_sources[artifact]=fresh(artifact.parent.name,artifact,
                            read(artifact.with_name("seal.json")),digest(root.parent/"audit/input.json"))
                    if not audited_stage_sources[artifact]:
                        raise ValueError("stale analytical stage")
                observation=row["validation_result"]
                if (not row["evidence_fields"] or not row["test_reference"] or (not observation and observation not in (0,False))
                        or digest(artifact)!=row["evidence_hash"] or digest(implementation)!=row["implementation_sha256"]
                        or source_field_digest(artifact,row["evidence_fields"])!=row["selected_evidence_sha256"]):
                    raise ValueError("evidence, selected fields, or implementation changed")
            except (KeyError, OSError, IndexError, TypeError, ValueError) as error:
                errors.append(f"{identifier} invalid proof: {error}")
        else:
            errors.append(f"{identifier} has an unsupported acceptance status")
    return errors


@contextmanager
def export_lock(root):
    """Serialize clause writers, independently from the analytical worker lock."""
    folder = root/"requirements"
    with (folder/".export.lock").open("a") as stream:
        fcntl.flock(stream,fcntl.LOCK_EX)
        yield


def publish(root, rows, metadata):
    """Stage a complete export before publishing its identity record.

    Roll back an interrupted live replacement on ordinary exceptions. After
    process death a reader comparing the receipt, JSON and CSV rejects mixed
    generations. Re-running the adjudication repairs a mixed generation.
    """
    folder = root/"requirements"
    payloads = {
        "clauses.json": json.dumps(rows,separators=(",",":"),allow_nan=False).encode(),
        "clauses.csv": csv_text(rows).encode(),
    }
    receipt = metadata|{"export_sha256": {key:hashlib.sha256(data).hexdigest() for key,data in payloads.items()}}
    payloads["traceability.json"]=json.dumps(receipt,separators=(",",":"),allow_nan=False).encode()
    with export_lock(root):
        staged = {}
        committed = []
        prior = {key:(folder/key).read_bytes() if (folder/key).exists() else None for key in payloads}
        try:
            for key,data in payloads.items():
                with NamedTemporaryFile(dir=folder,delete=False) as stream:
                    staged[key]=Path(stream.name)
                    stream.write(data)
                    stream.flush()
                    os.fsync(stream.fileno())
            for key,temp in staged.items():
                temp.replace(folder/key)
                committed.append(key)
        except BaseException:
            for key in reversed(committed):
                if prior[key] is None:
                    (folder/key).unlink()
                else:
                    with NamedTemporaryFile(dir=folder,delete=False) as backup:
                        backup.write(prior[key])
                        restore=Path(backup.name)
                    restore.replace(folder/key)
            raise
        finally:
            for temp in staged.values():
                temp.unlink(missing_ok=True)
