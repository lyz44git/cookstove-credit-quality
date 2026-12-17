"""Reproduce the headline of Gill-Wiehl, Kammen & Haya (2024, Nature Sustainability).

Runs the authors' own arithmetic (two notebooks from their public repository, audited:
pandas/numpy only, reads and writes local .xlsx files) in a scratch copy under data/work/,
so the repository files are never modified. Outputs derived numbers only.

Usage: python -I src/reproduce_gillwiehl.py data/raw/gillwiehl_repo
"""
import json
import pathlib
import shutil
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
    code = "\n\n".join(cells)
    # The recreation notebook names an earlier input file (9_11_23) that the repo replaced by 9_27_23.
    return code.replace("9_11_23_python_inputs", "9_27_23_python_inputs").replace("np.int(", "int(")


def run(repo):
    repo = pathlib.Path(repo).resolve()
    work = ROOT / "data" / "work" / "gw_run"
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    for f in repo.glob("*.xlsx"):
        shutil.copy(f, work / f.name)
    cwd = os.getcwd()
    os.chdir(work)
    try:
        ns_rec = {"__name__": "recreation"}
        exec(compile(notebook_code(repo / RECREATION_NB), RECREATION_NB, "exec"), ns_rec)
        ns = {"__name__": "all_factors"}
        exec(compile(notebook_code(repo / ALL_FACTORS_NB, STOP_MARKER), ALL_FACTORS_NB, "exec"), ns)
    finally:
        os.chdir(cwd)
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
        "recreation_abs_pct_off_median": float(pct_off.median()),
        "recreation_share_within_10pct": float((pct_off <= 10).mean()),
    }
    return head, per_row, per_project


if __name__ == "__main__":
    head, per_row, per_project = run(sys.argv[1])
    out = ROOT / "results"
    out.mkdir(exist_ok=True)
    (out / "gw_headline.json").write_text(json.dumps(head, indent=1))
    per_row.to_csv(out / "gw_rows.csv", index=False)
    per_project.to_csv(out / "gw_projects.csv", index=False)
    print(json.dumps(head, indent=1))
