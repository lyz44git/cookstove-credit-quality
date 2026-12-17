"""Reconcile the credit totals used as weights (reads results/ only; run after Parts 1 and 2).

The authors' all-factors notebook sums `total_verified_credits.unique()`, which drops a project whose total
equals another project's total. This script reports the three totals in play and the rows behind the gaps.
"""
import json
import pathlib

import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]


def run():
    head = json.loads((ROOT / "results/gw_headline.json").read_text())
    proj = pd.read_csv(ROOT / "results/gw_projects.csv")
    rows = pd.read_csv(ROOT / "results/gw_rows.csv")
    by_type = json.loads((ROOT / "results/decomposition.json").read_text())["by_type"]
    tot = proj["total_verified_credits"]
    dup_amount = proj[tot.duplicated(keep=False)][["protocol_id", "total_verified_credits"]]
    per = rows.groupby("protocol_id")["total_verified_credits"].nunique()
    conflicting = {p: sorted(rows.loc[rows["protocol_id"] == p, "total_verified_credits"].unique().tolist()) for p in per[per > 1].index}
    types = rows.groupby("protocol_id")["stove"].nunique()
    multi_type = {p: sorted(rows.loc[rows["protocol_id"] == p, "stove"].unique().tolist()) for p in types[types > 1].index}
    out = {
        "notebook_total_unique_amounts": head["total_verified_credits"],
        "sum_of_project_totals": float(tot.sum()),
        "sum_of_by_type_totals": float(sum(r["total_verified_credits"] for r in by_type)),
        "projects_sharing_an_amount": dup_amount.to_dict("records"),
        "projects_with_conflicting_totals": conflicting,
        "projects_in_more_than_one_credit_type": multi_type,
        "note": "by-type totals count a project's full total in each credit type it spans",
    }
    (ROOT / "results/weights_reconciliation.json").write_text(json.dumps(out, indent=1))
    return out


if __name__ == "__main__":
    print(json.dumps(run(), indent=1))
