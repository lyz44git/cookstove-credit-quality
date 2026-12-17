"""Ash weight, recalled fuel spending and old-stove use in a public randomized experiment:
Berkouwer & Dean (2022, AER), Nairobi charcoal-stove (Jikokoa) study, openICPSR 166661.
The experiment was designed and run by those authors; this script reanalyses their public data.

Identification follows their Table 2: stove purchase (jikokoa) instrumented by the randomly drawn
BDM price (price_USD), controlling for elicited WTP, attention and credit arms, and their
baseline controls; heteroskedasticity-robust (HC1) standard errors.

Usage: python -I src/kenya_rct.py data/raw/kenya_stove_166661/unzipped
"""
import json
import pathlib
import sys

import numpy as np
import pandas as pd
import pyreadstat

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import gw_model as g  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[1]
FILE = "Data/Clean/Visit123_E1_analysis_replication.dta"
ASH_FILE = "Data/Clean/Visit123_analysis_replication_noPII.dta"
CONTROLS = ("d_charcoalbuy_KSH spend50 savings_KSH b_incomeself_KSH RiskAverse CreditConstrained b_residents "
            "b_children d_jikokoalast_years v1_beliefs_annual_mean v1_beliefs_annual_sd").split()
USAGE_LABELS = {0: "never", 1: "every day", 2: "a few times a week", 3: "a few times a month", 4: "a few times a year"}


def load(unzipped):
    df, _ = pyreadstat.read_dta(str(pathlib.Path(unzipped) / FILE))
    return df


RECALL_QUANTILE = 0.99


def winsor_p99(s):
    return s.clip(upper=s.quantile(RECALL_QUANTILE))


def iv_2sls(data, y, endog="jikokoa", instr="price_USD", exog=("finwtp_USD",), arms=("treata", "treatc"), controls=CONTROLS):
    cols = [y, endog, instr, *exog, *arms, *controls]
    d = data[cols].dropna()
    X_exog = [np.ones(len(d))] + [d[c].to_numpy(float) for c in (*exog, *controls)]
    for a in arms:  # arm fixed effects (Stata i.treata i.treatc)
        for lev in sorted(d[a].unique())[1:]:
            X_exog.append((d[a] == lev).to_numpy(float))
    W = np.column_stack(X_exog)
    # Exactly identified IV. Partial out the same controls in both stages.
    # This avoids an n-by-n projection and squaring the condition number of Z.
    n, k = len(W), W.shape[1] + 1
    x = d[[instr, endog, y]].to_numpy(float)
    fit, _, rank, _ = np.linalg.lstsq(W, x, rcond=None)
    if rank < W.shape[1] or n <= k:
        raise ValueError("Rank-deficient controls or no residual degrees of freedom")
    z, buy, outcome = (x - W @ fit).T
    zz, zd = z @ z, z @ buy
    if np.isclose(zz, 0) or np.isclose(zd, 0):
        raise ValueError("Instrument has no independent first-stage variation")
    beta, price = (z @ outcome) / zd, zd / zz
    e = outcome - beta * buy

    def hc1_variance(error, denominator):
        return n / (n - k) * np.sum((z * error) ** 2) / denominator**2

    first_var = hc1_variance(buy - price * z, zz)
    return dict(n=n, beta=float(beta), se=float(np.sqrt(hc1_variance(e, zd))),
                se_homoskedastic=float(np.sqrt((e @ e) * zz / n) / abs(zd)),
                first_stage_price=float(price), first_stage_F=float(price**2 / first_var) if first_var > 0 else None,
                mean_y_high_price=float(d.loc[data.loc[d.index, "bdmlo"] == 0, y].mean()),
                mean_y_nonbuyers=float(d.loc[d[endog] == 0, y].mean()))


def match_ash_inputs(unzipped, merged_visits):
    """Tables.do reads the pre-merge file. Match before dropping incomplete IV records."""
    cols = ["respondent_id", "Visit3", "ihs_bucket_kg_st", "bucket_kg_st", "jikokoa",
            "price_USD", "finwtp_USD", "treata", "treatc", "bdmlo", *CONTROLS]
    source, _ = pyreadstat.read_dta(str(pathlib.Path(unzipped) / ASH_FILE), usecols=cols)
    original = source.loc[source["Visit3"].eq(1), cols]
    def keyed(frame):
        return frame[cols].set_index("respondent_id", verify_integrity=True).sort_index()
    if not keyed(original).equals(keyed(merged_visits)):
        raise ValueError("Ash IV records differ between the authors' visit and endline files")
    return {"table_source": ASH_FILE, "endline_source": FILE, "matched_visits": len(original)}


def run(unzipped):
    raw = load(unzipped)
    if raw["respondent_id"].isna().any() or not raw["respondent_id"].is_unique:
        raise ValueError("Expected one record per respondent")
    out = {"n_households_file": int(len(raw)), "baseline_controls": len(CONTROLS),
           "recall_upper_quantile": RECALL_QUANTILE}
    v3 = raw[raw["Visit3"] == 1].copy()
    out["ash_input_check"] = match_ash_inputs(unzipped, v3)
    v3["char_week_usd"] = winsor_p99(v3["g_char_week_v3_USD"])
    v3["char_month_kg"] = winsor_p99(v3["char_used_month_kg"])
    v3["ihs_char_week"] = np.arcsinh(v3["char_week_usd"])
    v3["log_char_month_kg"] = np.log(v3["char_month_kg"].where(v3["char_month_kg"] > 0))
    est = {}
    for y in ["char_week_usd", "ihs_char_week", "char_month_kg", "log_char_month_kg", "ihs_bucket_kg_st"]:
        r = iv_2sls(v3, y)
        if y in ("char_week_usd", "char_month_kg"):
            r["pct_of_nonbuyer_mean"] = r["beta"] / r["mean_y_nonbuyers"]
            r["pct_of_high_price_mean"] = r["beta"] / r["mean_y_high_price"]
        else:
            r["approx_pct"] = float(np.expm1(r["beta"]))
        est[y] = r
    e1 = raw[(raw["Visit2"] == 1) & (raw["Endline1"] == 1)].copy()
    e1["char_week_usd_1y"] = winsor_p99(e1["el1_g_char_week_USD"])
    r = iv_2sls(e1, "char_week_usd_1y")
    r["pct_of_nonbuyer_mean"] = r["beta"] / r["mean_y_nonbuyers"]
    est["char_week_usd_1y"] = r
    out["iv"] = est
    # CleanV3.do supplies IHS of ash weight standardized to 25 days. Only
    # the unit changes here. This is a diagnostic for the exponential approximation.
    ash = est["ihs_bucket_kg_st"]
    if not np.allclose(np.arcsinh(v3["bucket_kg_st"]), v3["ihs_bucket_kg_st"], equal_nan=True):
        raise ValueError("Unexpected IHS definition for the ash outcome")
    v3["ihs_grams"] = np.arcsinh(1000 * v3["bucket_kg_st"])
    grams = iv_2sls(v3, "ihs_grams")
    if grams["n"] != ash["n"]:
        raise ValueError("Ash unit sensitivity changed sample")
    out["ash"] = {
        "approx_reduction": -ash["approx_pct"],
        "approx_95_interval": [-float(np.expm1(ash["beta"] + sign * 1.96 * ash["se"])) for sign in (1, -1)],
        "approx_reduction_ihs_grams": -float(np.expm1(grams["beta"])),
        "grams_n": grams["n"],
    }

    out["stacking"] = {
        "1m": old_stove_path(v3[v3["jikokoa"] == 1]),
        "1y": old_stove_path(raw[(raw["jikokoa"] == 1) & (raw["Endline1"] == 1)], "el1_"),
    }
    return out


def fraction(count, n):
    return {"count": int(count), "n": int(n), "share": float(count / n) if n else None}


def old_stove_path(buyers, prefix=""):
    """Survey flow in Visit 3 and Endline 1. Unasked buyers outside the path remain unknown."""
    own, kept, works, freq = (buyers[prefix + key] for key in
                              ["g_jikokoa", "g_c5_jiko", "g_c5_3_work", "g_c5_3_usage"])
    for field in (own, kept, works):
        if not field.dropna().isin([0, 1]).all():
            raise ValueError(f"Invalid yes/no code in {field.name}")
    for field, gate in ((kept, own), (works, kept), (freq, works)):
        if not field.notna().equals(gate.eq(1)):
            raise ValueError(f"Unexpected missing or out-of-route answer in {field.name}")
    if not freq.dropna().isin(USAGE_LABELS).all():
        raise ValueError("Unknown frequency code")
    weekly = int(freq.isin([1, 2]).sum())
    return {
        "buyers_at_followup": len(buyers),
        "owns_jikokoa": fraction(own.eq(1).sum(), own.count()),
        "kept_given_owner": fraction(kept.eq(1).sum(), kept.count()),
        "working_given_kept": fraction(works.eq(1).sum(), works.count()),
        "weekly_given_working": fraction(weekly, freq.count()),
        "weekly_given_owner": fraction(weekly, kept.count()),
        "weekly_lower_bound_all_followup_buyers": fraction(weekly, len(buyers)),
        "frequency_given_working": {label: int(freq.eq(code).sum()) for code, label in USAGE_LABELS.items()},
    }


def charcoal_comparison(rec, adj):
    """Charcoal component only. A genuine zero project consumption is a valid observation."""
    def domestic(df):
        return df.stove.eq("gs_imp_charcoal") & df.stove_year_cohort.ne("commercial")

    cand = domestic(rec)
    if not cand.equals(domestic(adj)):
        raise ValueError("Charcoal eligibility differs across workbooks")
    saved_only = cand & rec.protocol_id.eq("GS447")  # recreation_explanation!B10
    missing_base = cand & ~saved_only & (
        rec.kg_charcoal_baseline.astype(float).le(0) | adj.kg_charcoal_baseline.astype(float).le(0))
    keep = cand & ~saved_only & ~missing_base
    if not keep.any():
        raise ValueError("No comparable charcoal records")
    excel_rows = lambda mask: (rec.index[mask] + 3).tolist()
    result = {
        "rows_considered": int(cand.sum()), "rows_kept": int(keep.sum()),
        "kept_excel_rows": excel_rows(keep),
        "exclusions": [{"reason": why, "protocol_id": pid, "excel_rows": excel_rows(mask & rec.protocol_id.eq(pid))}
                       for why, mask in [("baseline encodes savings", saved_only),
                                         ("nonpositive charcoal baseline", missing_base)]
                       for pid in rec.loc[mask, "protocol_id"].unique()],
    }
    for name, df in [("project_claimed", rec), ("gillwiehl_adjusted", adj)]:
        c = df.loc[keep]
        if not c.protocol_type.eq("GS TPDDTEC").all():
            raise ValueError("Usage adjustment applies only to GS TPDDTEC rows")
        x = c[["kg_charcoal_baseline", "kg_charcoal_project", "project_usage", "project_stacking"]].astype(float)
        if (not np.isfinite(x).all().all() or x.kg_charcoal_project.lt(0).any()
                or not x.project_usage.between(0, 1).all() or not x.project_stacking.between(0, 1).all()):
            raise ValueError("Invalid fuel or usage input")
        sav = 1 - x.kg_charcoal_project / x.kg_charcoal_baseline
        project_means = sav.groupby(c.protocol_id).mean()
        result[name] = dict(
            n_rows=len(c), n_projects=len(project_means),
            savings_share_median=float(sav.median()), savings_share_p25=float(sav.quantile(.25)),
            savings_share_p75=float(sav.quantile(.75)),
            savings_share_median_of_project_means=float(project_means.median()),
            usage_values=sorted(x.project_usage.unique().tolist()),
            stacking_inputs_all_zero=bool(x.project_stacking.eq(0).all()))
        if name == "gillwiehl_adjusted":
            usage = sav * x.project_usage * (1 - g.KPT_USAGE_MAX / 2)
            net = usage * (1 - x.project_stacking * g.KPT_STACK_MAX / 2)
            result[name].update(net_of_usage_median=float(usage.median()),
                                net_of_usage_p25=float(usage.quantile(.25)),
                                net_of_usage_p75=float(usage.quantile(.75)),
                                net_before_adoption_median=float(net.median()))
    return result


def methodology_assumptions(repo):
    return charcoal_comparison(*g.aligned_inputs(repo))


if __name__ == "__main__":
    out = run(sys.argv[1])
    if len(sys.argv) > 2:
        out["methodology_charcoal"] = methodology_assumptions(sys.argv[2])
    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "results/kenya_rct.json").write_text(json.dumps(out, indent=1, allow_nan=False))
    print(json.dumps(out, indent=1, allow_nan=False))
