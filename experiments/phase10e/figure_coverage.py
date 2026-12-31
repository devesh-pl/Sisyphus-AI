"""Build a per-figure coverage matrix from the verified rendered atlas and tables."""
from csv import DictReader

from experiments.phase10e.closeout_verify import CLOSE, read, write
from experiments.phase10e.completion import ROOT
from experiments.phase10e.completion_gates import figure_review
from experiments.phase10e.design import digest


def build():
    folder=ROOT/"figures"
    path=folder/"manifest.json"
    manifest=read(path)
    if not figure_review(manifest):
        raise ValueError("Figure render and numerical proofs do not match the published files")
    atlas=[]
    for row in manifest["historical"]+manifest["new"]:
        original=isinstance(row["id"],int)
        identifier=f'{row["id"]:02d}' if original else row["id"]
        files=CLOSE/"figures" if original else folder
        with (files/f"{identifier}.csv").open(newline="") as stream:
            reader=DictReader(stream)
            columns=reader.fieldnames
            count=sum(1 for _ in reader)
        hashes=row["files"] if original else row["file"]
        atlas.append(dict(id=identifier,title=row["title"],source=row["numerics"]["inputs"] if original else row["source"],
             csv_columns=columns,csv_rows=count,files=hashes,caption=row["caption"],
             units=row["numerics"]["units"] if original else row["unit"],visual=row["visual"],correction=row.get("correction"),
             generating_code="experiments/phase10e/closeout_figures.py" if original else "experiments/phase10e/completion_figures.py"))
    if len({r["id"] for r in atlas})!=len(atlas) or any(not r["csv_rows"] for r in atlas):
        raise ValueError("Figure table census differs")
    write(folder/"coverage-matrix.json",dict(figures=atlas,manifest_sha256=digest(path)))


if __name__=="__main__":
    build()
