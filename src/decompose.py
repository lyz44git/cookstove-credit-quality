"""Own extension (MODELED): attribute the over-crediting factor across assumptions and
translate its uncertainty into a buyer-side discount.

Usage: python -I src/decompose.py data/raw/gillwiehl_repo
Needs results of src/reproduce_gillwiehl.py (data/work/gw_run/VERS.xlsx).
"""
import json
import pathlib
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import gw_model as g  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[1]


def compare_to_notebook(df, vers, corrected, published):
    """Replay the pinned notebook's legacy stream, then measure drift under the new stream."""
    rng = np.random.RandomState(4)
    n = 10_000
    d = {}
    for name, tri in g.TRI.items():
        d[name] = rng.triangular(*tri, n)[None, :]
        d["req_" + name] = rng.uniform(0, tri[1], n)[None, :]
    for name in ("fnrb", "kpt_usage", "kpt_stacking"):
        d[name] = np.empty((len(df), n))
    for i, row in df.iterrows():
        mode = row.expfNRB_bailis
        d["fnrb"][i] = rng.triangular(row.mfNRB_bailis, mode, 1.1 * mode, n)
        d["kpt_usage"][i] = rng.uniform(0, g.KPT_USAGE_MAX, n)
        d["kpt_stacking"][i] = rng.uniform(0, g.KPT_STACK_MAX, n)
    if not published.protocol_id.equals(df.protocol_id):
        raise ValueError("Notebook and model IDs are out of order")
    ref = published["mean"].to_numpy()
    same = vers / g.corrected_vers(df, d).mean(axis=1)
    np.testing.assert_allclose(same, ref, rtol=1e-10, atol=0)
    return {"n_rows": len(ref), "same_stream_max_relative_error": float(np.max(abs(same / ref - 1))),
            "new_stream_max_relative_error": float(np.max(abs(vers / corrected.mean(axis=1) / ref - 1)))}


SCREEN = 10
INTERVAL = (5, 95)


def inverse_p10(q):
    lower = float(np.percentile(q, SCREEN))
    return 1 / lower if lower > 0 else None


def run(repo, n_draws=10000, seed=4):
    df = g.load_inputs(repo)
    vers = pd.read_excel(ROOT / "data/work/gw_run/VERS.xlsx").iloc[1:, 1].to_numpy(float)
    if len(vers) != len(df) or np.any(vers <= 0) or not np.isfinite(vers).all():
        raise ValueError("Expected one positive recreated claim per workbook record")
    weights = g.row_weights(df)
    d = g.draw(df, n_draws, seed)
    out = {}

    # 1. Point decomposition of log(over-crediting) at expected inputs (Shapley over the four switchable factors)
    dm = g.expected_inputs(df)
    cache = {}

    def logQ(S):
        S = frozenset(S)
        if S not in cache:
            cache[S] = float(np.log(g.quality_share(df, vers, g.corrected_vers(df, dm, S)).mean()))
        return cache[S]

    total = -logQ(g.FACTORS)
    other = -logQ(())
    sh = {k: -v for k, v in g.shapley(logQ).items()}
    shares = {**{k: sh[k] / total for k in g.FACTORS}, "other": other / total}
    empirical = {k: x.mean(axis=1, keepdims=True) for k, x in d.items()}
    former = g.support(weights, vers, g.corrected_vers(df, empirical))[0]
    out["point"] = dict(over_crediting_at_simulated_input_means=float(1 / former),
                        n_switches=len(g.FACTORS), n_subsets=len(cache),
                        over_crediting_at_expected_inputs=float(np.exp(total)),
                        over_crediting_other_only=float(np.exp(other)),
                        factor_multipliers={k: float(np.exp(v)) for k, v in {**sh, "other": other}.items()},
                        log_shares=shares)

    # 2. Uncertainty: distribution of Q over draws, and variance share removed by fixing each input group
    v_full = g.corrected_vers(df, d)
    out["replication"] = compare_to_notebook(df, vers, v_full, pd.read_csv(ROOT / "results/gw_rows.csv"))
    q = g.support(weights, vers, v_full)
    if np.any(q <= 0):
        raise ValueError("Log over-crediting requires positive pooled support")
    lq = -np.log(q)
    base_var = lq.var()
    groups = dict(adoption=["adoption", "req_adoption"], usage=["usage", "req_usage", "kpt_usage"],
                  stacking=["stacking", "req_stacking", "kpt_stacking"], fnrb=["fnrb"])
    var_share = {}
    for k, keys in groups.items():
        dk = dict(d)
        for key in keys:
            dk[key] = dm[key]
        var_share[k] = float(1 - (-np.log(g.quality_share(df, vers, g.corrected_vers(df, dk)))).var() / base_var)
    pct = lambda a, p: float(np.percentile(a, p))  # noqa: E731
    out["uncertainty"] = dict(
        screen_percentile=SCREEN, interval_percentiles=INTERVAL,
        n_draws=n_draws, seed=seed, fnrb_common_seed=seed + 1, credits_per_tonne_at_p10=inverse_p10(q),
        Q_mean=float(q.mean()), Q_p5=pct(q, INTERVAL[0]), Q_p10=pct(q, SCREEN), Q_p50=pct(q, 50), Q_p95=pct(q, INTERVAL[1]),
        over_crediting_p5=float(1 / pct(q, INTERVAL[1])), over_crediting_p50=float(1 / pct(q, 50)), over_crediting_p95=float(1 / pct(q, INTERVAL[0])),
        variance_share_removed_by_fixing=var_share)

    # Common and row-specific fNRB have exactly the same marginal means.
    # Sensitivity: fNRB uncertainty common to all projects (one quantile draw shared by every row)
    rng = np.random.default_rng(seed + 1)
    u = np.broadcast_to(rng.uniform(size=n_draws), d["fnrb"].shape)
    lo, mode = g._num(df, "mfNRB_bailis"), g._num(df, "expfNRB_bailis")
    dc = dict(d, fnrb=g._tri_ppf(u, lo, mode, mode * 1.1))
    qc_all = g.quality_share(df, vers, g.corrected_vers(df, dc))
    dcf = dict(dc, fnrb=dm["fnrb"])
    out["uncertainty"]["fnrb_common_across_projects"] = dict(
        Q_p10=pct(qc_all, 10), Q_p50=pct(qc_all, 50), Q_p90=pct(qc_all, 90),
        variance_share_fnrb=float(1 - (-np.log(g.quality_share(df, vers, g.corrected_vers(df, dcf)))).var() / (-np.log(qc_all)).var()))

    # Re-run the adoption diagnostic with one independent shock per project.
    # Hold the original usage, stacking and fNRB draws paired across scenarios.
    codes, ids = pd.factorize(df["protocol_id"], sort=True)
    independent = []
    for extra_seed in range(seed + 1000, seed + 1003):
        gen = np.random.default_rng(extra_seed)
        shape = (len(ids), n_draws)
        alt = dict(d, adoption=gen.triangular(*g.TRI["adoption"], size=shape)[codes],
                   req_adoption=gen.uniform(0, g.TRI["adoption"][1], size=shape)[codes])
        alt_q = g.support(weights, vers, g.corrected_vers(df, alt))
        fixed = dict(alt, adoption=dm["adoption"], req_adoption=dm["req_adoption"])
        fixed_q = g.support(weights, vers, g.corrected_vers(df, fixed))
        independent.append(dict(seed=extra_seed, credits_per_tonne_at_p10=inverse_p10(alt_q),
                                log_variance_removed=float(1 - np.log(fixed_q).var() / np.log(alt_q).var())))
    out["uncertainty"]["independent_adoption_by_project"] = independent

    # Use the same exposure weights within each type and in the pool. For a
    # mixed project this allocates a share of its weight, not the full weight twice.
    design = df.monitoring_period.eq("PDD").to_numpy()
    cat = df["stove"]
    rows = []
    rebuilt = np.zeros_like(q)
    for c in sorted(cat.unique()):
        m = cat.eq(c).to_numpy()
        qc = g.support(weights[m], vers[m], v_full[m])
        amount = float(weights[m].sum())
        rebuilt += amount * qc / weights.sum()
        old = df.loc[m].reset_index(drop=True)
        rows.append(dict(credit_type=c, n_projects=int(df.loc[m, "protocol_id"].nunique()),
                         n_design=int(df.loc[m & design, "protocol_id"].nunique()),
                         allocated_weight=round(amount, 6),
                         former_full_weight=float(old.groupby("protocol_id").total_verified_credits.first().sum()),
                         former_credits_per_tonne_at_p10=inverse_p10(g.quality_share(old, vers[m], v_full[m])),
                         Q_p50=pct(qc, 50), Q_p10=pct(qc, 10), Q_p90=pct(qc, 90),
                         credits_per_tonne_at_p10=inverse_p10(qc)))
    if not np.allclose(rebuilt, q, rtol=1e-12, atol=1e-14):
        raise ValueError("Type portfolios fail to reconstruct pooled support")
    out["by_type"] = rows
    point = g.corrected_vers(df, dm)
    exposure = g._num(df, "stove_days")[:, 0] * vers
    out["weight_checks"] = {
        "pooled_weight": round(float(weights.sum()), 6),
        "type_p10_max_over_min": max(r["Q_p10"] for r in rows) / min(r["Q_p10"] for r in rows),
        "type_p50_max_over_min": max(r["Q_p50"] for r in rows) / min(r["Q_p50"] for r in rows),
        "recreated_claim_weights_point": 1 / float(g.support(g.row_weights(df, exposure), vers, point)[0]),
        "without_design_point": 1 / float(g.support(weights[~design], vers[~design], point[~design])[0]),
        "without_design_credits_per_tonne_at_p10": inverse_p10(g.support(weights[~design], vers[~design], v_full[~design])),
        "capped_credits_per_tonne_at_p10": inverse_p10(g.support(weights, vers, np.minimum(v_full, vers[:, None]))),
        "negative_draw_projects": sorted(df.loc[(v_full < 0).any(axis=1), "protocol_id"].unique()),
        "rows_mean_support_above_one": int(np.sum(v_full.mean(axis=1) > vers)),
    }
    return out, q


if __name__ == "__main__":
    res, q = run(sys.argv[1])
    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "results/decomposition.json").write_text(json.dumps(res, indent=1, allow_nan=False))
    np.save(ROOT / "data/work/q_draws.npy", q)
    print(json.dumps(res, indent=1, allow_nan=False))
