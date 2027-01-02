"""Check E9 audit coverage, publication cross-references and locked numerical claims."""
import csv
from math import isclose
from pathlib import Path

from experiments.phase10e.closeout_verify import read, write
from experiments.phase10e.design import digest
from experiments.phase11.closeout_evidence import CLEAN, PUBLIC
from experiments.phase11.planning import OUT, ROOT

LITERATURE = OUT / "literature"
RECEIPT = LITERATURE / "verification.json"
FIELDS = {
    "identifier", "title", "authors", "year", "version_or_venue", "metadata_url",
    "full_text", "reviewed_sections", "objective", "mathematical_formulation",
    "population", "models_or_participants", "tasks_and_environments",
    "controls_and_interventions", "outcomes", "statistical_methods", "findings",
    "limitations", "overlap", "defensible_difference",
}
NATIVE_INDEXES = {"Google Scholar", "Semantic Scholar", "arXiv", "Crossref",
                  "OpenAlex", "DBLP", "IEEE Xplore", "ACM Digital Library"}
DIMENSIONS = ("Experimental design", "Measurement framework", "Solver-certified persistence",
              "Representation-dependent withdrawal", "Mathematical formulation",
              "Predictive framework", "Cybersecurity application")
PAPER_IDS = {"2610.31895v1", "2606.28733v3", "2607.10059v2",
             "DBLP:conf/nips/MaZZYYJLKH24", "2607.25308v1", "2309.03882v4",
             "10.18653/v1/2024.findings-acl.333", "2609.25647v1",
             "10.1161/CIRCULATIONAHA.115.017719", "10.1145/3337772", "2610.27739v1"}


def require(condition, message):
    """Fail the audit with the specific missing or inconsistent evidence."""
    if not condition:
        raise ValueError(message)


def compute():
    """Produce an offline recheck of the source-backed audit and manuscript claims."""
    inputs = [
        LITERATURE / "search-register.json", LITERATURE / "screening-register.json",
        LITERATURE / "study-matrix.csv", ROOT / "reports/PHASE_11_ORIGINALITY_AUDIT.md",
        ROOT / "reports/PHASE_11_CLOSEST_WORK_COMPARISON.md",
        ROOT / "reports/PHASE_11_E9_ACCEPTANCE.md",
        PUBLIC / "results.json", PUBLIC / "paper/research-paper.md",
        PUBLIC / "paper/technical-appendix.md", PUBLIC / "paper/executive-summary.md",
    ]
    queries = read(inputs[0])
    native = queries["native"]
    require(NATIVE_INDEXES <= {row["database"] for row in native},
            "A requested index is missing from the search or access log")
    require(all(row["query"] and row["timestamp_utc"] and row["access"] and row["url"]
                and (row["total"] is None or row["total"] >= len(row["hits"]))
                for row in native), "Missing query, provenance or retrieval count")
    successful = sorted({row["database"] for row in native if row["access"] == "results"})
    require({"arXiv", "Crossref", "OpenAlex", "PubMed"} <= set(successful)
            and len(queries["fallback"]) >= 6, "Broad cross-index evidence unavailable")

    screening = read(inputs[1])
    records = screening["records"]
    require(len({row["identifier"] for row in records}) == len(records)
            == screening["unique_candidates"] and all(row["routes"] and row["reason"] for row in records),
            "Screening must reconcile every unique candidate and individual decision")
    included = {row["identifier"] for row in records if row["disposition"] == "included_full_text"}
    with inputs[2].open(newline="") as stream:
        studies = list(csv.DictReader(stream))
    identifiers = {row["identifier"] for row in studies}
    require(identifiers == included and screening["full_text_reviews"] == len(studies) == len(included),
            "Full-text roster differs from screening decisions")
    require(all(FIELDS <= row.keys() and all(row[field] for field in FIELDS)
                and row["full_text"].startswith("https://") and row["metadata_url"].startswith("https://")
                for row in studies), "Study citation or methods evidence is incomplete")
    comparison = inputs[4].read_text()
    require(all(row["identifier"] in comparison and row["full_text"] in comparison for row in studies),
            "Reader-facing comparisons disagree with the full-text roster")
    audit = inputs[3].read_text()
    require(all(f"## {dimension}" in audit for dimension in DIMENSIONS),
            "An originality dimension is missing")
    require("10.21203/rs.3.rs-10839567/v1" in audit and
            any(row["disposition"] == "full_text_unavailable" for row in records),
            "Potentially relevant unavailable evidence must be disclosed")

    results = read(inputs[6])
    require(digest(inputs[6]) == digest(CLEAN / "results.json"),
            "Saved independent analytical output differs from published results")
    paper = inputs[7].read_text()
    appendix = inputs[8].read_text()
    summary = inputs[9].read_text()
    require(PAPER_IDS <= identifiers and all(ident in paper for ident in PAPER_IDS),
            "Manuscript reference is missing a reviewed publication identifier")
    require(paper.startswith("# Solver-certified infeasibility and prospective persistence in autonomous game agents\n\n## Abstract"),
            "The authorized unsigned title and abstract structure differ")
    expected = {"H1": (0.01337, -0.00927, 0.03807), "H2": (0.06524, -0.24317, 0.37324)}
    for name, locked in expected.items():
        row = results["primary"][name]
        shown = tuple(round(value, 5) for value in (row["estimate"], *row["interval"]))
        claim = f"{shown[0]:.5f} (97.5% interval {shown[1]:.5f} to {shown[2]:.5f}"
        require(shown == locked and row["verdict"] == "INCONCLUSIVE"
                and isclose(row["estimate"], row["independent_estimate"], abs_tol=1e-12)
                and all(claim in source for source in (paper, appendix, summary)),
                f"{name} differs from the locked estimates or manuscript")
    numeric = results["representation"]["R3/leave"]
    disagreement = sum(row["disagreements"] for row in numeric["disagreement_by_model_game"].values())
    opportunities = sum(row["n"] for row in numeric["disagreement_by_model_game"].values())
    post_loss = sum(row["post_gameplay"] for row in results["natural_persistence"].values())
    require((disagreement, opportunities, post_loss) == (127, 180, 11895)
            and isclose(disagreement / opportunities, numeric["estimate"])
            and all("70.6%" in source and "11,895" in source for source in (paper, summary))
            and "127 of 180" in audit, "Post-loss or representation measurements differ")
    holdouts = {key: row for key, row in results["holdings"].items()
                if key.startswith(("game/", "model/"))}
    require(len(holdouts) == 12 and all(row["holm_p_upper"] >= 0.05 for row in holdouts.values())
            and "No practical predictive improvement was established" in paper,
            "Manuscript transfer claim or adjusted results differ")
    return dict(
        checks=["query provenance", "screening reconciliation", "full-text methods coverage",
                "originality dimensions", "citation crosswalk", "sealed quantitative claims"],
        native_index_results=successful,
        screened=len(records), full_text_reviews=len(studies),
        primary={key: {"displayed": list(values), "verdict": "INCONCLUSIVE"} for key, values in expected.items()},
        numeric_disagreement={"changed": disagreement, "matched": opportunities},
        natural_post_loss_actions=post_loss, single_axis_holdouts=len(holdouts),
        minimum_holdout_holm_upper=min(row["holm_p_upper"] for row in holdouts.values()),
        sha256={str(path.relative_to(ROOT)): digest(path) for path in inputs},
    )


if __name__ == "__main__":
    write(RECEIPT, compute())
