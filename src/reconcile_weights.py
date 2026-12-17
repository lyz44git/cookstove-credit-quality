"""Keep the exact audit, project-ID aggregation and issuance cross-check separate."""
import json
import pathlib

import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
COMPARATOR = "9_29_23_df_v8_with_stove_extrap_vcm_final.xlsx"


def cross_check(repo, p):
    source = pd.read_excel(repo / COMPARATOR, usecols=["Project ID", "Total Credits Issued May 2023"])
    source = source.dropna(subset=["Project ID"])
    key = source["Project ID"].str.replace(" ", "", regex=False)
    if key.duplicated().any():
        raise ValueError("Duplicate normalized comparator ID")
    issued = source.set_index(key)["Total Credits Issued May 2023"]
    # The recreation and adjusted sheets differ in the ID at C149.
    rec = pd.read_excel(next(repo.glob("*_inputs_project_recreation_*.xlsx"))).iloc[1:]
    adj = pd.read_excel(next(repo.glob("*_baseline_adjusted_*.xlsx"))).iloc[1:]
    ids = rec.protocol_id.str.replace(" ", "", regex=False).groupby(adj.protocol_id)
    if ids.nunique().max() != 1 or ids.first().duplicated().any():
        raise ValueError("Project crosswalk is ambiguous")
    lookup = ids.first().reindex(p.index)
    if lookup.isna().any():
        raise ValueError("Missing recreation ID")
    comparison = lookup.map(issued)
    pdd = adj.monitoring_period.eq("PDD").groupby(adj.protocol_id)
    if pdd.nunique().max() != 1:
        raise ValueError("A project mixes PDD and monitoring records")
    design = pdd.first().reindex(p.index)
    matched = comparison.notna()
    exact = matched & comparison.eq(p.total_verified_credits)
    other = matched & ~exact & ~design
    return {
        "source_column": issued.name, "n_agree": int(exact.sum()),
        "design_ids": lookup[design].tolist(),
        "design_weight": float(p.total_verified_credits[design].sum()),
        "design_zero_issued": int(comparison[design].eq(0).sum()),
        "other_discrepancies": {i: {"audit_weight": float(p.total_verified_credits[i]),
                                    "issuance": float(comparison[i])} for i in p.index[other]},
        "unmatched_ids": lookup[~matched].tolist(),
        "lookup_using_recreation_id": {k: v for k, v in lookup.items() if k.replace(" ", "") != v},
        "note": "This is a historical snapshot in the authors' repository. Missing matches remain unknown.",
    }


def run():
    results = ROOT / "results"
    head = json.loads((results / "gw_headline.json").read_text())
    p = pd.read_csv(results / "gw_projects.csv").set_index("protocol_id", verify_integrity=True)
    rows = pd.read_csv(results / "gw_rows.csv")
    by_type = json.loads((results / "decomposition.json").read_text())["by_type"]
    tot = p.total_verified_credits
    pid = rows.protocol_id
    sd = rows.stove_days
    if not (rows["mean"] > 0).all() or not (sd > 0).all():
        raise ValueError("Jensen comparison needs positive row ratios and stove-days")
    sw = sd / sd.groupby(pid).transform("sum")
    rp = (rows["mean"] * sw).groupby(pid).sum()
    qp = (sw / rows["mean"]).groupby(pid).sum()
    supported = rows.total_verified_credits / pid.map(rp)
    if not (np.allclose(rp.reindex(p.index), p.project_over_crediting)
            and np.isclose(rows.total_verified_credits.unique().sum(), head["total_verified_credits"], rtol=1e-12)
            and np.isclose(supported.unique().sum(), head["credits_after_correction"], rtol=1e-12)):
        raise ValueError("Notebook and exported rows disagree")
    groups = rows.groupby("protocol_id")
    conflicting = {k: sorted(s.unique().tolist()) for k, s in groups.total_verified_credits if s.nunique() > 1}
    multi = {k: sorted(s.unique().tolist()) for k, s in groups.stove if s.nunique() > 1}
    out = {
        "notebook_total_unique_amounts": head["total_verified_credits"],
        "notebook_corrected_unique_amounts": head["credits_after_correction"],
        "sum_of_project_totals": float(tot.sum()),
        "sum_of_corrected_project_totals": float(p.over_credited_total.sum()),
        "sum_of_by_type_totals": float(sum(r["allocated_weight"] for r in by_type)),
        "former_sum_of_by_type_totals": float(sum(r["former_full_weight"] for r in by_type)),
        "projects_sharing_an_amount": tot[tot.duplicated(keep=False)].reset_index().to_dict("records"),
        "projects_with_conflicting_totals": conflicting,
        "projects_in_more_than_one_credit_type": multi,
        "same_rows_and_project_weights": {
            "ratio_first": float(tot.sum() / (tot / rp).sum()),
            "share_first": float(tot.sum() / (tot * qp).sum()),
        },
        "issuance_check": cross_check(ROOT / "data/raw/gillwiehl_repo", p),
        "note": "The notebook sums distinct amounts on both sides. The project CSV keeps the first amount per ID.",
    }
    (results / "weights_reconciliation.json").write_text(json.dumps(out, indent=1, allow_nan=False))
    return out


if __name__ == "__main__":
    print(json.dumps(run(), indent=1))
