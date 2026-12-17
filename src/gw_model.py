"""Vectorised re-implementation of the Gill-Wiehl et al. (2024) 'all factors' corrected estimate,
with switches so each assumption can be set to the project's own (claimed) value or to the
authors' corrected distribution. Used for the decomposition and buyer-discount analysis.

All outputs of this module are MODELED: they depend on the parameter ranges the authors chose.
Constants and formulas follow Gill-Wiehl_et_al_Figure_3a_all_factors.ipynb, including its quirks
(kerosene is computed but not added to totals; domestic ethanol baseline uses the commercial litre
column; commercial ethanol/pellet baselines use the domestic share columns).
"""
from itertools import combinations
from math import factorial
import pathlib

import numpy as np
import pandas as pd

REC_FILE = "9_27_23_python_inputs_project_recreation_gillwiehl_et_al.xlsx"
ADJ_FILE = "9_27_23_python_inputs_charc_firewood_baseline_adjusted_gillwiehl_et_al.xlsx"

GWP_CH4, GWP_CH4_RENEW, GWP_N2O = 30, 28, 298
NCV = dict(firewood=0.016, charcoal=0.027, lpg=0.045, ethanol=0.027, pellets=0.017)
# Fixed-shape triangular ranges used by the authors (adoption, usage, stacking)
TRI = dict(adoption=(0.40, 0.58, 0.92), usage=(0.16, 0.52, 0.85), stacking=(0.193, 0.673, 0.99))
KPT_USAGE_MAX, KPT_STACK_MAX = 0.53, 0.29
FACTORS = ("adoption", "usage", "stacking", "fnrb")


def validate_alignment(rec, adj):
    """VERS follows recreation order. The pinned sheets have a unique external row key."""
    keys = ["stove", "verified_credits", "total_verified_credits"]
    if (rec.duplicated(keys).any() or not rec[keys].equals(adj[keys])
            or not rec["protocol_type"].equals(adj["protocol_type"])
            or not rec["country"].str.strip().equals(adj["country"].str.strip())
            or not np.allclose(rec.stove_days.astype(float), adj.stove_days.astype(float), rtol=1e-12)):
        raise ValueError("Recreation and adjusted workbook rows are not aligned")
    # Excel C149 differs in the pinned release. Do not rewrite the authors' IDs.
    different = rec.protocol_id != adj.protocol_id
    known = (rec.index == 146) & rec.protocol_id.eq("VCS 2077") & adj.protocol_id.eq("GS 2077")
    if (different & ~known).any():
        raise ValueError("Unexpected project ID mismatch")


def aligned_inputs(repo):
    rec, adj = (pd.read_excel(pathlib.Path(repo) / f).iloc[1:].reset_index(drop=True)
                for f in (REC_FILE, ADJ_FILE))
    validate_alignment(rec, adj)
    return rec, adj


def load_inputs(repo):
    return aligned_inputs(repo)[1]


def _num(df, col):
    values = pd.to_numeric(df[col], errors="raise").to_numpy(float)
    if not np.isfinite(values).all():
        raise ValueError(f"Non-finite input in {col}")
    return values[:, None]


def _fw(kg, f):
    return NCV["firewood"] * kg / 1000 * (f * (95.1 + 0.58 * GWP_CH4) + (1 - f) * (0.58 * GWP_CH4_RENEW))


def _ch(kg, f):
    return NCV["charcoal"] * kg / 1000 * (
        f * (114.75 + 0.255 * GWP_CH4) + (1 - f) * (0.255 * GWP_CH4_RENEW)
        + 87.725 + 2.06 * GWP_CH4 + 0.0075 * GWP_N2O)


def _lpg(kg):
    return NCV["lpg"] * kg / 1000 * (82.8 + 0.117 * GWP_CH4 + 0.000188 * GWP_N2O)


def _eth(litres, kg_per_l):
    return NCV["ethanol"] * litres * kg_per_l / 1000 * (-9.78 + 0.61 * GWP_CH4 + 0.05 * GWP_N2O)


def _pel(kg):
    return NCV["pellets"] * kg / 1000 * (0.105 * GWP_CH4)


def net_fuel_emissions(df, f):
    """Baseline minus project emissions per stove-day before adoption/usage/stacking (tCO2e)."""
    n = lambda c: _num(df, c)  # noqa: E731
    be = (n("prc_firewood_baseline") * _fw(n("kg_firewood_baseline"), f)
          + n("prc_charcoal_baseline") * _ch(n("kg_charcoal_baseline"), f)
          + n("prc_lpg_baseline") * _lpg(n("kg_lpg_baseline"))
          + n("prc_ethanol_baseline") * _eth(n("l_ethanol_baseline_commercial"), n("kg_per_liter_ethanol_baseline"))
          + n("prc_pellets_baseline") * _pel(n("kg_pellets_baseline")))
    be += (n("prc_firewood_baseline_commercial") * _fw(n("kg_firewood_baseline_commercial"), f)
           + n("prc_charcoal_baseline_commercial") * _ch(n("kg_charcoal_baseline_commercial"), f)
           + n("prc_lpg_baseline_commercial") * _lpg(n("kg_lpg_baseline_commercial"))
           + n("prc_ethanol_baseline") * _eth(n("l_ethanol_baseline_commercial"), n("kg_per_liter_ethanol_baseline"))
           + n("prc_pellets_baseline") * _pel(n("kg_pellets_baseline")))
    pe = (n("prc_firewood_project") * _fw(n("kg_firewood_project"), f)
          + n("prc_charcoal_project") * _ch(n("kg_charcoal_project"), f)
          + n("prc_lpg_project") * _lpg(n("kg_lpg_project"))
          + n("prc_ethanol_project") * _eth(n("l_ethanol_project"), n("kg_per_liter_ethanol_project"))
          + n("prc_pellets_project") * _pel(n("kg_pellets_project")))
    pe += (n("prc_firewood_project_commercial") * _fw(n("kg_firewood_project_commercial"), f)
           + n("prc_charcoal_project_commercial") * _ch(n("kg_charcoal_project_commercial"), f)
           + n("prc_lpg_project_commercial") * _lpg(n("kg_lpg_project_commercial"))
           + n("prc_ethanol_project_commercial") * _eth(n("l_ethanol_project_commercial"), n("kg_per_liter_ethanol_project"))
           + n("prc_pellets_project_commercial") * _pel(n("kg_pellets_project_commercial")))
    return be - pe


def draw(df, n_draws=10000, seed=4):
    """Random inputs. Adoption/usage/stacking draws are shared across projects (parameter
    uncertainty, as in the authors' code); fNRB and the KPT adjustments are drawn per row."""
    rng = np.random.default_rng(seed)
    R = len(df)
    d = {k: rng.triangular(*TRI[k], size=n_draws)[None, :] for k in TRI}
    d["req_adoption"] = rng.uniform(0, TRI["adoption"][1], n_draws)[None, :]
    d["req_usage"] = rng.uniform(0, TRI["usage"][1], n_draws)[None, :]
    d["req_stacking"] = rng.uniform(0, TRI["stacking"][1], n_draws)[None, :]
    lo, mode = _num(df, "mfNRB_bailis"), _num(df, "expfNRB_bailis")
    u = rng.uniform(size=(R, n_draws))
    d["fnrb"] = _tri_ppf(u, lo, mode, mode * 1.1)
    d["kpt_usage"] = rng.uniform(0, KPT_USAGE_MAX, (R, n_draws))
    d["kpt_stacking"] = rng.uniform(0, KPT_STACK_MAX, (R, n_draws))
    return d


def _tri_ppf(u, a, c, b):
    a, c, b = np.broadcast_arrays(a, c, b)
    width = np.where(b - a > 0, b - a, 1.0)
    fc = (c - a) / width
    left = a + np.sqrt(u * width * (c - a))
    right = b - np.sqrt((1 - u) * width * (b - c))
    out = np.where(u < fc, left, right)
    return np.where(b - a > 0, out, a)


def expected_inputs(df):
    """Analytic input means, one column. The middle triangular parameter is the mode."""
    means = {name: np.array([[sum(tri) / 3]]) for name, tri in TRI.items()}
    means.update({"req_" + key: np.array([[tri[1] / 2]]) for key, tri in TRI.items()})
    lo, mode = _num(df, "mfNRB_bailis"), _num(df, "expfNRB_bailis")
    means.update(fnrb=(lo + mode + mode * 1.1) / 3,
                 kpt_usage=np.array([[KPT_USAGE_MAX / 2]]),
                 kpt_stacking=np.array([[KPT_STACK_MAX / 2]]))
    return means


def components(df, d):
    """Corrected (adoption, usage, stacking) per row x draw, following the authors' branches,
    and the project's claimed values."""
    pt, pid, coh = df["protocol_type"].astype(str), df["protocol_id"].astype(str), df["stove_year_cohort"].astype(str)
    pA, pU, pS = _num(df, "project_adoption"), _num(df, "project_usage"), _num(df, "project_stacking")
    R, N = len(df), d["adoption"].shape[1]
    ones = np.ones((R, N))
    A, U, S = pA * ones, pU * ones, pS * ones
    com = (coh == "commercial").to_numpy()[:, None]
    kU = pU * (1 - d["kpt_usage"])
    kS = pS * d["kpt_stacking"]

    def setrows(mask, a=None, u=None, s=None):
        m = mask.to_numpy()[:, None] if hasattr(mask, "to_numpy") else mask
        nonlocal A, U, S
        if a is not None:
            A = np.where(m, a * ones, A)
        if u is not None:
            U = np.where(m, u * ones, U)
        if s is not None:
            S = np.where(m, s * ones, S)

    noncom = ~com
    setrows((pt == "GS TPDDTEC").to_numpy()[:, None] & (pid != "GS2758").to_numpy()[:, None] & noncom, d["adoption"], kU, kS)
    setrows((pt == "GS Simplified").to_numpy()[:, None] & noncom, d["adoption"], d["usage"], d["stacking"])
    setrows((pt == "CDM AMS II G").to_numpy()[:, None] & (pid != "GS10974").to_numpy()[:, None] & noncom,
            d["adoption"], d["usage"], d["stacking"])
    setrows((pt == "CDM AMS I E").to_numpy()[:, None] & noncom, d["adoption"], d["usage"], None)
    setrows((pid == "GS2758").to_numpy()[:, None], d["req_adoption"], kU, kS)
    setrows((pid == "GS10974").to_numpy()[:, None] & noncom, d["req_adoption"], d["req_usage"], d["req_stacking"])
    claimed = dict(adoption=pA * ones, usage=pU * ones, stacking=pS * ones, fnrb=_num(df, "fNRB_project") * ones)
    corrected = dict(adoption=A, usage=U, stacking=S, fnrb=d["fnrb"])
    return corrected, claimed


def corrected_vers(df, d, use_corrected=FACTORS):
    """Credits per stove-day under the authors' emission factors and fuel inputs, with each factor in
    `use_corrected` at the corrected draw and the others at the project's claimed value."""
    corr, claim = components(df, d)
    pick = {k: (corr[k] if k in use_corrected else claim[k]) for k in FACTORS}
    net = net_fuel_emissions(df, pick["fnrb"])
    m = pick["adoption"] * pick["usage"] * (1 - pick["stacking"])
    le = (_num(df, "leakage_tCO2e") + _num(df, "other_tCO2e_reduction")) / (
        _num(df, "n_devices_domestic") + _num(df, "n_devices_commercial")) / (
        _num(df, "project_days") + _num(df, "project_days_commercial"))
    return _num(df, "rebound") * (net * m - le) * _num(df, "more_than_one_stove_adj") * _num(df, "leakage_default")


def row_weights(df, exposure=None):
    """Distribute each project weight exactly once, in proportion to stove-days by default."""
    pid = df["protocol_id"]
    totals = _num(df, "total_verified_credits")[:, 0]
    exposure = _num(df, "stove_days")[:, 0] if exposure is None else np.asarray(exposure, float)
    if (pid.isna().any() or not np.isfinite(exposure).all()
            or np.any(totals <= 0) or np.any(exposure <= 0)):
        raise ValueError("Missing project, nonpositive weight or invalid exposure")
    weights = pd.Series(totals, index=df.index)
    for key, vals in weights.groupby(pid):
        if vals.nunique() > 1:
            if key != "GS2744" or set(vals) != {33637, 38512}:
                raise ValueError(f"Unresolved project weight conflict for {key}")
            # The first audit value also matches the companion May issuance workbook.
            weights.loc[vals.index] = 33637
    denom = pd.Series(exposure, index=df.index).groupby(pid).transform("sum")
    return weights.to_numpy() * (exposure / denom.to_numpy())


def support(weights, claims, corrected):
    """Weighted mean of row ratios. Keep signed row reductions and ratios above one."""
    claims = np.asarray(claims, float)
    if (claims.shape != weights.shape or corrected.ndim != 2 or len(corrected) != len(claims)
            or not np.isfinite(claims).all() or np.any(claims <= 0)
            or not np.isfinite(corrected).all() or weights.sum() <= 0):
        raise ValueError("Invalid claim, weight or corrected value")
    return np.sum((weights / weights.sum())[:, None] * (corrected / claims[:, None]), axis=0)


def quality_share(df, vers_claimed, v):
    """Modeled support per nominal credit using mixed audit weights."""
    return support(row_weights(df), vers_claimed, v)


def shapley(value_of):
    """Exact Shapley values for the four factors given value_of(frozenset) -> scalar."""
    n, out = len(FACTORS), {}
    for k in FACTORS:
        others = [f for f in FACTORS if f != k]
        tot = 0.0
        for r in range(n):
            for S in combinations(others, r):
                wgt = factorial(r) * factorial(n - r - 1) / factorial(n)
                tot += wgt * (value_of(frozenset(S) | {k}) - value_of(frozenset(S)))
        out[k] = tot
    return out
