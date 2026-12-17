"""Reproduce the headline of Gill-Wiehl, Kammen & Haya (2024, Nature Sustainability).

Runs the authors' own arithmetic (two notebooks from their public repository, audited:
reads inputs and writes local .xlsx files) in a scratch copy under data/work/,
so the repository files are never modified. Exports project fields and derived estimates.

Usage: python -I src/reproduce_gillwiehl.py data/raw/gillwiehl_repo
"""
import hashlib
import json
import pathlib
import shutil
import tempfile
import sys
import os

import matplotlib

matplotlib.use("Agg")
import pandas as pd  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[1]
RECREATION_NB = "Gill-Wiehl_et_al_project_recreation.ipynb"
ALL_FACTORS_NB = "Gill-Wiehl_et_al_Figure_3a_all_factors.ipynb"
STOP_MARKER = "print(total_over_crediting)"  # last cell needed for the headline


def notebook_code(path, stop_marker=None):
    nb = json.loads(pathlib.Path(path).read_text())
    cells = []
    for c in nb["cells"]:
        if c["cell_type"] != "code":
            continue
        src = "".join(c["source"])
        src = "\n".join(l for l in src.splitlines() if not l.lstrip().startswith("%"))
        cells.append(src)
        if stop_marker and stop_marker in src:
            break
    else:
        if stop_marker:
            raise ValueError(f"Expected stopping cell not found in {path}")
    code = "\n\n".join(cells)
    # The recreation notebook names an earlier input file (9_11_23) that the repo replaced by 9_27_23.
    return code.replace("9_11_23_python_inputs", "9_27_23_python_inputs")


def verify_inputs(repo, kenya=None):
    """Read expected hashes from the versioned input manifest in data/README.md."""
    manifest = {}
    for line in (ROOT / "data/README.md").read_text().splitlines():
        if line.startswith("| `"):
            name, digest = line.split("`")[1::2]
            manifest[name] = digest
    files = [RECREATION_NB, ALL_FACTORS_NB,
             "9_27_23_python_inputs_project_recreation_gillwiehl_et_al.xlsx",
             "9_27_23_python_inputs_charc_firewood_baseline_adjusted_gillwiehl_et_al.xlsx"]
    inputs = [(repo / name, name) for name in files]
    if kenya is not None:
        comparator = "9_29_23_df_v8_with_stove_extrap_vcm_final.xlsx"
        inputs.append((repo / comparator, comparator))
        for filename in ("Visit123_E1_analysis_replication.dta", "Visit123_analysis_replication_noPII.dta"):
            relative = pathlib.Path("Data/Clean") / filename
            inputs.append((kenya / relative, f"unzipped/{relative.as_posix()}"))
        archive = kenya.parent / "166661-V1.zip"
        if archive.exists():
            inputs.append((archive, archive.name))
    for path, key in inputs:
        if not path.is_file():
            raise FileNotFoundError(f"Missing {path}. Follow data/README.md.")
        with path.open("rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != manifest[key]:
                raise ValueError(f"SHA-256 mismatch for {path}. Check the release in data/README.md.")
    return files


def run(repo, kenya=None):
    repo = pathlib.Path(repo).resolve()
    files = verify_inputs(repo, kenya)
    output = ROOT / "data/work/gw_run"
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        work = pathlib.Path(temp)
        for name in files:
            if name.endswith(".xlsx"):
                shutil.copyfile(repo / name, work / name)
        cwd = os.getcwd()
        os.chdir(work)
        try:
            ns_rec = {"__name__": "recreation"}
            exec(compile(notebook_code(repo / RECREATION_NB), RECREATION_NB, "exec"), ns_rec)
            ns = {"__name__": "all_factors"}
            exec(compile(notebook_code(repo / ALL_FACTORS_NB, STOP_MARKER), ALL_FACTORS_NB, "exec"), ns)
        finally:
            os.chdir(cwd)
        (work / "VERS.xlsx").replace(output / "VERS.xlsx")
    pct_off = pd.Series(ns_rec["percent_off_results"], dtype=float)
    per_row = ns["df_info"].copy()
    per_project = ns["df_total"].drop_duplicates("protocol_id")[
        ["protocol_id", "category", "country", "total_verified_credits", "project_over_crediting", "over_credited_total"]
    ]
    head = {
        "times_over_credited": float(ns["reported_value"]),
        "ci_lower_authors_formula": float(ns["ci_lower"]),
        "ci_upper_authors_formula": float(ns["ci_upper"]),
        "total_verified_credits": float(ns["total_verified_credits"]),
        "credits_after_correction": float(ns["total_over_crediting"]),
        "n_projects": int(per_project.shape[0]),
        "n_rows_project_period_cohort": int(per_row.shape[0]),
        "mean_project_over_crediting_stove_day_weighted": float(ns["df_project_weighted_stove_days"].mean().iloc[0]),
        "recreation_max_gap_pct": float(pct_off.max()),
        "recreation_abs_pct_off_median": float(pct_off.median()),
        "recreation_share_within_10pct": float((pct_off <= 10).mean()),
    }
    return head, per_row, per_project


if __name__ == "__main__":
    head, per_row, per_project = run(sys.argv[1], pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else None)
    out = ROOT / "results"
    out.mkdir(exist_ok=True)
    (out / "gw_headline.json").write_text(json.dumps(head, indent=1))
    per_row.to_csv(out / "gw_rows.csv", index=False)
    per_project.to_csv(out / "gw_projects.csv", index=False)
    print(json.dumps(head, indent=1))
