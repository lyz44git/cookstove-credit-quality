"""Realised fuel savings and stove stacking in a public randomized experiment:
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

ROOT = pathlib.Path(__file__).resolve().parents[1]
FILE = "Data/Clean/Visit123_E1_analysis_replication.dta"
CONTROLS = ("d_charcoalbuy_KSH spend50 savings_KSH b_incomeself_KSH RiskAverse CreditConstrained b_residents "
            "b_children d_jikokoalast_years v1_beliefs_annual_mean v1_beliefs_annual_sd").split()
USAGE_LABELS = {0: "never", 1: "every day", 2: "a few times a week", 3: "a few times a month", 4: "a few times a year"}


def load(unzipped):
    df, _ = pyreadstat.read_dta(str(pathlib.Path(unzipped) / FILE))
    return df


def winsor_p99(s):
    return s.clip(upper=s.quantile(0.99))


def iv_2sls(data, y, endog="jikokoa", instr="price_USD", exog=("finwtp_USD",), arms=("treata", "treatc"), controls=CONTROLS):
    cols = [y, endog, instr, *exog, *arms, *controls]
    d = data[cols].dropna()
    X_exog = [np.ones(len(d))] + [d[c].to_numpy(float) for c in (*exog, *controls)]
    for a in arms:  # arm fixed effects (Stata i.treata i.treatc)
        for lev in sorted(d[a].unique())[1:]:
            X_exog.append((d[a] == lev).to_numpy(float))
    W = np.column_stack(X_exog)
    X = np.column_stack([d[endog].to_numpy(float), W])
    Z = np.column_stack([d[instr].to_numpy(float), W])
    yv = d[y].to_numpy(float)
    PZ = Z @ np.linalg.pinv(Z.T @ Z) @ Z.T
    Xh = PZ @ X
    b = np.linalg.solve(Xh.T @ X, Xh.T @ yv)
    e = yv - X @ b
    n, k = X.shape
    bread = np.linalg.inv(Xh.T @ Xh)
    meat = (Xh * e[:, None] ** 2).T @ Xh
    V = bread @ meat @ bread * n / (n - k)
    # first stage
    g = np.linalg.lstsq(Z, X[:, 0], rcond=None)[0]
    u = X[:, 0] - Z @ g
    Vg = np.linalg.inv(Z.T @ Z) @ ((Z * u[:, None] ** 2).T @ Z) @ np.linalg.inv(Z.T @ Z) * n / (n - Z.shape[1])
    return dict(n=int(n), beta=float(b[0]), se=float(np.sqrt(V[0, 0])),
                first_stage_price=float(g[0]), first_stage_F=float(g[0] ** 2 / Vg[0, 0]),
                mean_y_high_price=float(d.loc[data.loc[d.index, "bdmlo"] == 0, y].mean()),
                mean_y_nonbuyers=float(d.loc[d[endog] == 0, y].mean()))


def run(unzipped):
    raw = load(unzipped)
    out = {"n_households_file": int(len(raw))}
    v3 = raw[raw["Visit3"] == 1].copy()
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

    # Stacking and continued use among buyers (descriptive; buyers are self-selected by WTP and price)
    buy = v3[v3["jikokoa"] == 1]
    st = {"n_buyers_visit3": int(len(buy))}
    own = buy["g_jikokoa"].dropna()
    st["still_own_jikokoa_1m"] = dict(n=int(len(own)), share=float((own == 1).mean()))
    tj = buy["g_c5_jiko"].dropna()
    st["kept_traditional_jiko_1m"] = dict(n=int(len(tj)), share=float((tj == 1).mean()))
    w = buy.loc[buy["g_c5_jiko"] == 1, "g_c5_3_work"].dropna()
    st["traditional_jiko_works_given_kept_1m"] = dict(n=int(len(w)), share=float((w == 1).mean()))
    us = buy["g_c5_3_usage"].dropna()
    st["traditional_jiko_use_freq_1m"] = {USAGE_LABELS[int(k)]: int(v) for k, v in us.value_counts().sort_index().items()}
    st["traditional_jiko_weekly_or_more_share_of_asked_1m"] = float(us.isin([1, 2]).mean()) if len(us) else None
    b1 = raw[(raw["jikokoa"] == 1) & (raw["Endline1"] == 1)]
    own1 = b1["el1_g_jikokoa"].dropna()
    st["still_own_jikokoa_1y"] = dict(n=int(len(own1)), share=float((own1 == 1).mean()))
    tj1 = b1["el1_g_c5_jiko"].dropna()
    st["kept_traditional_jiko_1y"] = dict(n=int(len(tj1)), share=float((tj1 == 1).mean()))
    us1 = b1["el1_g_c5_3_usage"].dropna()
    st["traditional_jiko_use_freq_1y"] = {USAGE_LABELS[int(k)]: int(v) for k, v in us1.value_counts().sort_index().items()}
    st["traditional_jiko_weekly_or_more_share_of_asked_1y"] = float(us1.isin([1, 2]).mean()) if len(us1) else None
    # share of all buyers (asked or not) who use the old stove at least weekly, counting not-kept/not-asked as no use
    st["weekly_old_stove_use_share_of_buyers_1y_lower_bound"] = float(us1.isin([1, 2]).sum() / len(own1)) if len(own1) else None
    out["stacking"] = st
    return out


def methodology_assumptions(repo):
    """Charcoal-stove assumptions in the Gill-Wiehl project inputs (project-claimed vs their adjusted)."""
    rec = pd.read_excel(pathlib.Path(repo) / "9_27_23_python_inputs_project_recreation_gillwiehl_et_al.xlsx").iloc[1:]
    adj = pd.read_excel(pathlib.Path(repo) / "9_27_23_python_inputs_charc_firewood_baseline_adjusted_gillwiehl_et_al.xlsx").iloc[1:]
    res = {}
    for name, df in [("project_claimed", rec), ("gillwiehl_adjusted", adj)]:
        c = df[(df["stove"] == "gs_imp_charcoal") & (df["stove_year_cohort"].astype(str) != "commercial")].copy()
        for col in ["kg_charcoal_baseline", "kg_charcoal_project", "project_adoption", "project_usage", "project_stacking"]:
            c[col] = pd.to_numeric(c[col], errors="coerce")
        c = c[c["kg_charcoal_baseline"] > 0]
        sav = 1 - c["kg_charcoal_project"] / c["kg_charcoal_baseline"]
        res[name] = dict(n_rows=int(len(c)), n_projects=int(c["protocol_id"].nunique()),
                         savings_share_median=float(sav.median()), savings_share_p25=float(sav.quantile(.25)), savings_share_p75=float(sav.quantile(.75)),
                         kg_saved_per_day_median=float((c["kg_charcoal_baseline"] - c["kg_charcoal_project"]).median()),
                         baseline_kg_per_day_median=float(c["kg_charcoal_baseline"].median()),
                         usage_median=float(c["project_usage"].median()), stacking_median=float(c["project_stacking"].median()))
        if name == "gillwiehl_adjusted":
            # Their corrected chain for GS TPDDTEC domestic rows: usage x (1 - U(0, 0.53)), stacking x U(0, 0.29)
            net = sav * c["project_usage"] * (1 - 0.53 / 2) * (1 - c["project_stacking"] * 0.29 / 2)
            res[name]["net_share_before_adoption_median"] = float(net.median())
            res[name]["net_share_with_mean_adoption_median"] = float(net.median() * (0.40 + 0.58 + 0.92) / 3)
    return res


if __name__ == "__main__":
    out = run(sys.argv[1])
    if len(sys.argv) > 2:
        out["methodology_charcoal"] = methodology_assumptions(sys.argv[2])
    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "results/kenya_rct.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))
