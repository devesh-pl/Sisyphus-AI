"""Operational authorization stored separately from enrollment and protocol."""
from experiments.phase10e.design import OUT, digest
from experiments.pilot10 import read


def load_window(run, manifest):
    """This authorization is bound to the original run and cannot roll over."""
    pointer = run / "active-window.json"
    number = read(pointer)["number"] if pointer.is_file() else 2
    if type(number) is not int or number < 2:
        raise ValueError("Invalid window number")
    window = read(run / f"window-{number}.json")
    if (window["number"] != number or window["protocol_hash"] != manifest["protocol_hash"]
            or window["manifest_sha256"] != digest(OUT / "manifests/full_enrollment.json")
            or window["deadline"] != window["authorized_start"] + 36000
            or window["collection_cutoff"] != window["deadline"] - 900):
        raise ValueError("Invalid continuation authorization")
    return {key: window[key] for key in ("authorized_start", "deadline", "collection_cutoff")}
