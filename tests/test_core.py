import json
import pathlib
import sys

import numpy as np
import pandas as pd
import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import gw_model as g  # noqa: E402
import kenya_rct as k  # noqa: E402


def test_triangular_ppf_matches_numpy_moments():
    u = np.random.default_rng(0).uniform(size=200_000)
    x = g._tri_ppf(u, 0.2, 0.5, 0.9)
    assert abs(x.mean() - (0.2 + 0.5 + 0.9) / 3) < 2e-3
    assert x.min() >= 0.2 and x.max() <= 0.9
    assert np.all(g._tri_ppf(u[:5], 0.3, 0.3, 0.3) == 0.3)  # degenerate range


def test_shapley_is_exact_and_symmetric():
    w = dict(adoption=0.3, usage=0.2, stacking=0.1, fnrb=0.05)
    v = lambda S: sum(w[s] for s in S) + 0.1 * ("adoption" in S and "usage" in S)  # noqa: E731
    sh = g.shapley(v)
    assert abs(sum(sh.values()) - (v(frozenset(g.FACTORS)) - v(frozenset()))) < 1e-12
    assert abs(sh["adoption"] - sh["usage"] - 0.1) < 1e-12  # interaction split equally


def test_quality_share_is_one_when_model_equals_claim():
    df = pd.DataFrame(dict(protocol_id=["a", "a", "b"], stove_days=[1, 3, 2], total_verified_credits=[10, 10, 30]))
    vers = np.array([2.0, 4.0, 1.0])
    v = np.tile(vers[:, None], (1, 4))
    assert np.allclose(g.quality_share(df, vers, v), 1.0)
    assert np.allclose(g.quality_share(df, vers, v / 2), 0.5)


def test_iv_recovers_known_effect():
    rng = np.random.default_rng(1)
    n = 4000
    price = rng.uniform(0, 30, n)
    wtp = rng.uniform(0, 40, n)
    u = rng.normal(size=n)
    buy = (wtp - price + 3 * u > 0).astype(float)  # buying is endogenous (u also moves y)
    y = 5 - 1.5 * buy + 2 * u + rng.normal(size=n)
    d = pd.DataFrame(dict(y=y, jikokoa=buy, price_USD=price, finwtp_USD=wtp, treata=rng.integers(0, 3, n),
                          treatc=rng.integers(0, 3, n), bdmlo=(price < 15).astype(float)))
    r = k.iv_2sls(d, "y", controls=())
    assert abs(r["beta"] + 1.5) < 4 * r["se"]
    assert r["first_stage_F"] > 100


@pytest.mark.skipif(not (ROOT / "results/gw_headline.json").exists(), reason="run src/reproduce_gillwiehl.py first")
def test_headline_reproduces_paper():
    h = json.loads((ROOT / "results/gw_headline.json").read_text())
    assert round(h["times_over_credited"], 1) == 9.2
    assert h["n_projects"] == 51


@pytest.mark.skipif(not (ROOT / "results/decomposition.json").exists(), reason="run src/decompose.py first")
def test_decomposition_adds_up():
    p = json.loads((ROOT / "results/decomposition.json").read_text())["point"]
    assert abs(sum(p["log_shares"].values()) - 1) < 1e-9
    assert abs(np.prod(list(p["factor_multipliers"].values())) - p["over_crediting_at_expected_inputs"]) < 1e-6


@pytest.mark.skipif(not (ROOT / "results/kenya_rct.json").exists(), reason="run src/kenya_rct.py first")
def test_kenya_matches_published_table2_col5():
    r = json.loads((ROOT / "results/kenya_rct.json").read_text())["iv"]["ihs_bucket_kg_st"]
    assert round(r["beta"], 2) == -0.48 and round(r["se"], 2) == 0.08 and r["n"] == 796


def test_ash_inference_and_unit_check():
    res = json.loads((ROOT / "results/kenya_rct.json").read_text())
    iv = res["iv"]["ihs_bucket_kg_st"]
    assert iv["n"] == res["ash"]["grams_n"] == 796
    assert iv["se"] == pytest.approx(.08219266, abs=1e-7)
    assert iv["se_homoskedastic"] == pytest.approx(.08301623, abs=1e-7)
    assert iv["first_stage_F"] == pytest.approx(480.53774, abs=1e-4)
    assert res["ash"]["approx_reduction"] == pytest.approx(.38181, abs=1e-5)
    assert res["ash"]["approx_reduction_ihs_grams"] == pytest.approx(.42523, abs=1e-5)


def test_iv_rejects_constant_instrument():
    data = pd.DataFrame({"price_USD": 3, "jikokoa": [0, 1, 0, 1], "y": [3, 9, 5, 4]})
    with pytest.raises(ValueError, match="first-stage"):
        k.iv_2sls(data, "y", controls=(), arms=(), exog=())


@pytest.mark.parametrize("wave,buyers,owners,kept,working,weekly", [
    ("1m", 559, 544, 411, 226, 80), ("1y", 516, 507, 288, 138, 34)])
def test_old_stove_questionnaire(wave, buyers, owners, kept, working, weekly):
    s = json.loads((ROOT / "results/kenya_rct.json").read_text())["stacking"][wave]
    assert s["buyers_at_followup"] == buyers
    assert s["owns_jikokoa"]["count"] == owners
    assert s["kept_given_owner"] == k.fraction(kept, owners)
    assert s["working_given_kept"] == k.fraction(working, kept)
    assert s["weekly_given_working"] == k.fraction(weekly, working)
    assert s["weekly_given_owner"] == k.fraction(weekly, owners)
    assert s["weekly_lower_bound_all_followup_buyers"] == k.fraction(weekly, buyers)
    assert sum(s["frequency_given_working"].values()) == working


def test_missing_frequency_is_not_silently_counted_as_never():
    broken = pd.DataFrame(dict(g_jikokoa=[1], g_c5_jiko=[1], g_c5_3_work=[1], g_c5_3_usage=[np.nan]))
    with pytest.raises(ValueError, match="out-of-route"):
        k.old_stove_path(broken)


def test_charcoal_exclusions_and_estimands():
    c = json.loads((ROOT / "results/kenya_rct.json").read_text())["methodology_charcoal"]
    assert c["kept_excel_rows"] == [45, 46, 54, 69, 126, 127, 128, 132, 133, 145]
    assert [(r["protocol_id"], r["excel_rows"]) for r in c["exclusions"]] == [
        ("GS447", [50, 51]), ("GS5642", [68])]
    x, y = c["project_claimed"], c["gillwiehl_adjusted"]
    assert x["n_projects"] == y["n_projects"] == 6
    assert x["savings_share_median"] == pytest.approx(.41559707)
    assert x["savings_share_median_of_project_means"] == pytest.approx(.56097474)
    assert y["savings_share_median"] == pytest.approx(.26759898)
    assert y["net_of_usage_median"] == y["net_before_adoption_median"] == pytest.approx(.1813994055)


def test_real_zero_is_valid_but_missing_fuel_is_not():
    x = pd.DataFrame([dict(stove="gs_imp_charcoal", stove_year_cohort="domestic", protocol_id="example",
                          protocol_type="GS TPDDTEC", kg_charcoal_baseline=2., kg_charcoal_project=0.,
                          project_usage=1., project_stacking=0.)])
    assert k.charcoal_comparison(x, x)["project_claimed"]["savings_share_median"] == 1
    with pytest.raises(ValueError, match="Invalid fuel"):
        k.charcoal_comparison(x, x.assign(kg_charcoal_project=np.nan))


def test_reordering_within_project_is_detected():
    x = pd.DataFrame(dict(stove=["a", "a"], verified_credits=[3, 4], total_verified_credits=[7, 7],
                          protocol_id=["p", "p"], protocol_type=["t", "t"], country=["c", "c"], stove_days=[1, 1]))
    g.validate_alignment(x, x)
    with pytest.raises(ValueError, match="not aligned"):
        g.validate_alignment(x, x.iloc[::-1].reset_index(drop=True))


def test_reconciliation_keeps_unknowns_and_reproduces_jensen_order():
    w = json.loads((ROOT / "results/weights_reconciliation.json").read_text())
    assert w["sum_of_project_totals"] - w["notebook_total_unique_amounts"] == 696
    assert w["projects_with_conflicting_totals"] == {"GS2744": [33637, 38512]}
    assert list(w["projects_in_more_than_one_credit_type"]) == ["GS7438"]
    comp = w["issuance_check"]
    assert comp["unmatched_ids"] == ["VCS1721"]
    assert comp["other_discrepancies"]["GS3112"] == {"audit_weight": 696, "issuance": 0}
    assert len(comp["design_ids"]) == comp["design_zero_issued"] == 8
    assert comp["n_agree"] == 41
    assert comp["lookup_using_recreation_id"] == {"GS 2077": "VCS2077"}
    x = w["same_rows_and_project_weights"]
    assert x["ratio_first"] == pytest.approx(9.2100374)
    assert x["share_first"] == pytest.approx(7.3250659)


def test_project_weight_conservation_and_unequal_claims():
    d = pd.DataFrame(dict(protocol_id=["a", "a", "b"], stove_days=[1, 3, 2], total_verified_credits=[10, 10, 30]))
    w = g.row_weights(d)
    assert np.allclose(w, [2.5, 7.5, 30])
    assert g.support(w, np.array([1, 4, 2]), np.array([[1.], [2.], [0.]]))[0] == pytest.approx(6.25 / 40)
    with pytest.raises(ValueError, match="conflict"):
        g.row_weights(d.assign(total_verified_credits=[10, 11, 30]))
    with pytest.raises(ValueError, match="Invalid claim"):
        g.support(w, np.zeros(3), np.ones((3, 1)))


def test_allocated_types_sum_to_pool_and_keep_design_rows():
    w = json.loads((ROOT / "results/weights_reconciliation.json").read_text())
    d = json.loads((ROOT / "results/decomposition.json").read_text())
    assert w["former_sum_of_by_type_totals"] - w["sum_of_by_type_totals"] == 103512
    assert w["sum_of_by_type_totals"] == w["sum_of_project_totals"] == d["weight_checks"]["pooled_weight"]
    assert sum(r["n_design"] for r in d["by_type"]) == 8
    for r in d["by_type"]:
        assert r["credits_per_tonne_at_p10"] == pytest.approx(1 / r["Q_p10"])


def test_point_and_dependence_sensitivity():
    d = json.loads((ROOT / "results/decomposition.json").read_text())
    u, p = d["uncertainty"], d["point"]
    assert p["n_switches"] == 4 and p["n_subsets"] == 16
    assert p["over_crediting_at_expected_inputs"] == pytest.approx(7.33020015)
    assert p["over_crediting_at_simulated_input_means"] == pytest.approx(7.31783594)
    assert u["variance_share_removed_by_fixing"]["adoption"] == pytest.approx(.81, abs=.005)
    assert all(.53 < v["log_variance_removed"] < .55 for v in u["independent_adoption_by_project"])
    assert u["credits_per_tonne_at_p10"] == pytest.approx(1 / u["Q_p10"])


def test_analytic_means_are_independent_of_simulation_draws():
    means = g.expected_inputs(pd.DataFrame({"mfNRB_bailis": [.1], "expfNRB_bailis": [.4]}))
    assert means["adoption"].item() == pytest.approx((.4 + .58 + .92)/3)
    assert means["fnrb"].item() == pytest.approx((.1 + .4 + .44)/3)
    assert means["req_adoption"].item() == .29


def test_same_stream_row_parity():
    d = json.loads((ROOT / "results/decomposition.json").read_text())
    head = json.loads((ROOT / "results/gw_headline.json").read_text())
    assert d["replication"]["n_rows"] == head["n_rows_project_period_cohort"] == 151
    assert d["replication"]["same_stream_max_relative_error"] < 1e-10
    assert head["recreation_max_gap_pct"] < 10


def test_readme_rendered_from_results():
    import re
    import readme
    text = (ROOT / "README.md").read_text()
    assert text == readme.render(ROOT)
    # No hard-coded numerals in the template's visible prose. Links have stable identifiers.
    template = (ROOT / "src/report.md.in").read_text()
    prose = re.sub(r"\]\([^)]*\)|\{[^}]+\}", "", template)
    assert not re.search(r"\d", prose)
    for path in re.findall(r"\]\((?!https://|#)([^)]+)\)", text):
        assert (ROOT / path).exists(), path


def test_only_pinned_workbooks_are_selected(monkeypatch):
    import reconcile_weights
    paths = []
    def read_table(path, **kwargs):
        paths.append(path.name)
        if path.name == reconcile_weights.COMPARATOR:
            return pd.DataFrame({"Project ID": ["GS 1"], "Total Credits Issued May 2023": [1]})
        return pd.DataFrame(dict(stove=["unit", "x"], verified_credits=[0, 1], total_verified_credits=[0, 1],
                                 protocol_id=["unit", "GS1"], protocol_type=["unit", "y"], country=["unit", "z"],
                                 stove_days=[0, 1], monitoring_period=["unit", "monitored"]))
    monkeypatch.setattr(pd, "read_excel", read_table)
    projects = pd.DataFrame({"total_verified_credits": [1]}, index=["GS1"])
    check = reconcile_weights.cross_check(ROOT, projects)
    assert check["n_agree"] == 1
    assert paths == [reconcile_weights.COMPARATOR, g.REC_FILE, g.ADJ_FILE]


def test_ash_visit_file_matches_before_complete_case_selection():
    kdata = json.loads((ROOT / "results/kenya_rct.json").read_text())
    audit = kdata["ash_input_check"]
    assert audit["table_source"] == k.ASH_FILE
    assert audit["endline_source"] == k.FILE
    assert audit["matched_visits"] == 924
    assert kdata["iv"]["ihs_bucket_kg_st"]["n"] < audit["matched_visits"] <= kdata["n_households_file"]
