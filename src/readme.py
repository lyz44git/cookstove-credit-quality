"""Populate the GitHub landing page from aggregate results. No access to raw files."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def render(root=ROOT):
    def result(name):
        return json.loads((root / "results" / name).read_text())

    h = result("gw_headline.json")
    w = result("weights_reconciliation.json")
    d = result("decomposition.json")
    k = result("kenya_rct.json")
    p, u = d["point"], d["uncertainty"]
    cases = u["independent_adoption_by_project"]
    alt = [x["log_variance_removed"] for x in cases]
    types = {r["credit_type"]: r for r in d["by_type"]}
    mc = k["methodology_charcoal"]
    check = w["issuance_check"]
    template = (root / "src/report.md.in").read_text()
    return template.format(
        h=h, w=w, check=check, p=p, u=u, sim=d["weight_checks"], replication=d["replication"],
        share=p["log_shares"], var=u["variance_share_removed_by_fixing"],
        alt_min=min(alt), alt_max=max(alt), types=types, mc=mc,
        k=k, iv=k["iv"]["ihs_bucket_kg_st"], ash=k["ash"], one=k["stacking"]["1m"],
        year=k["stacking"]["1y"], claim=mc["project_claimed"], adjusted=mc["gillwiehl_adjusted"],
        negative=", ".join(d["weight_checks"]["negative_draw_projects"]),
        recall_percentile=100 * k["recall_upper_quantile"],
        mixed=", ".join(w["projects_in_more_than_one_credit_type"]),
        conflict=", ".join(w["projects_with_conflicting_totals"]),
        discrepancy=", ".join(check["other_discrepancies"]), unknown=", ".join(check["unmatched_ids"]),
        excluded=mc["exclusions"], ratio=w["same_rows_and_project_weights"],
        p10=u["screen_percentile"], p05=u["interval_percentiles"][0], p95=u["interval_percentiles"][1],
        spend_month=-k["iv"]["char_week_usd"]["beta"], spend_year=-k["iv"]["char_week_usd_1y"]["beta"],
    )


if __name__ == "__main__":
    (ROOT / "README.md").write_text(render())
