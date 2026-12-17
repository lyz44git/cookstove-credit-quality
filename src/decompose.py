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
LABEL = dict(adoption="Adoption", usage="Usage", stacking="Stacking (old stove kept)", fnrb="fNRB",
             other="Fuel use, emission factors, charcoal conversion, rebound")


def run(repo, n_draws=10000, seed=4):
    df = g.load_inputs(repo)
    vers = pd.read_excel(ROOT / "data/work/gw_run/VERS.xlsx").iloc[1:, 1].to_numpy(float)
    d = g.draw(df, n_draws, seed)
    out = {}

    # 1. Point decomposition of log(over-crediting) at expected inputs (Shapley over the four switchable factors)
    dm = g.mean_draws(d)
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
    out["point"] = dict(over_crediting_at_expected_inputs=float(np.exp(total)),
                        over_crediting_other_only=float(np.exp(other)),
                        factor_multipliers={k: float(np.exp(v)) for k, v in {**sh, "other": other}.items()},
                        log_shares=shares)

    # 2. Uncertainty: distribution of Q over draws, and variance share removed by fixing each input group
    q = g.quality_share(df, vers, g.corrected_vers(df, d))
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
        n_draws=n_draws, seed=seed,
        Q_mean=float(q.mean()), Q_p5=pct(q, 5), Q_p10=pct(q, 10), Q_p50=pct(q, 50), Q_p95=pct(q, 95),
        over_crediting_p5=float(1 / pct(q, 95)), over_crediting_p50=float(1 / pct(q, 50)), over_crediting_p95=float(1 / pct(q, 5)),
        variance_share_removed_by_fixing=var_share)

    # 3. Buyer discount by credit type: share of a credit the model supports, and credits per tonne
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

    v_full = g.corrected_vers(df, d)
    cat = df["stove"].astype(str)
    rows = []
    for c in sorted(cat.unique()):
        m = (cat == c).to_numpy()
        sub = df.loc[m].reset_index(drop=True)
        qc = g.quality_share(sub, vers[m], v_full[m])
        rows.append(dict(credit_type=c, n_projects=int(sub["protocol_id"].nunique()),
                         total_verified_credits=float(pd.to_numeric(sub["total_verified_credits"]).groupby(sub["protocol_id"]).first().sum()),
                         Q_p50=pct(qc, 50), Q_p10=pct(qc, 10), Q_p90=pct(qc, 90),
                         credits_per_tonne_at_p10=float(1 / pct(qc, 10)) if pct(qc, 10) > 0 else float("inf")))
    out["by_type"] = rows
    return out, q


if __name__ == "__main__":
    res, q = run(sys.argv[1])
    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "results/decomposition.json").write_text(json.dumps(res, indent=1))
    np.save(ROOT / "data/work/q_draws.npy", q)
    print(json.dumps(res, indent=1))
