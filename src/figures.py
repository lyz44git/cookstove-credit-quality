"""Figures from results/*.json (no raw data needed)."""
import json
import pathlib

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[1]
R = lambda f: json.loads((ROOT / "results" / f).read_text())  # noqa: E731
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
INK, ACCENT, MUTED = "#1f2a44", "#c8553d", "#8a94a6"


def fig_decomposition():
    d = R("decomposition.json")["point"]
    order = ["other", "adoption", "usage", "fnrb", "stacking"]
    lab = {"other": "Fuel use, emission factors,\ncharcoal conversion, rebound", "adoption": "Adoption",
           "usage": "Usage", "fnrb": "fNRB", "stacking": "Stacking"}
    m = [d["factor_multipliers"][k] for k in order]
    fig, ax = plt.subplots(figsize=(6.2, 3.0))
    y = np.arange(len(order))[::-1]
    ax.barh(y, np.log(m), color=[ACCENT] + [INK] * 4, height=0.6)
    for yi, mi, k in zip(y, m, order):
        ax.text(np.log(mi) + 0.02, yi, f"x{mi:.2f}  ({d['log_shares'][k]*100:.0f}%)", va="center")
    ax.set_yticks(y, [lab[k] for k in order])
    ax.set_xlabel("log contribution to over-crediting (multipliers multiply to the total)")
    ax.set_xlim(0, np.log(max(m)) * 1.45)
    ax.set_title(f"Modeled: sources of x{d['over_crediting_at_expected_inputs']:.1f} over-crediting (Shapley)", loc="left", fontsize=9)
    fig.tight_layout()
    fig.savefig(ROOT / "figures/fig1_decomposition.png", dpi=200)


def fig_discount():
    rows = [r for r in R("decomposition.json")["by_type"]]
    rows.sort(key=lambda r: r["Q_p50"])
    fig, ax = plt.subplots(figsize=(6.2, 3.2))
    for i, r in enumerate(rows):
        ax.plot([r["Q_p10"], r["Q_p90"]], [i, i], color=MUTED, lw=3, solid_capstyle="round")
        ax.plot(r["Q_p50"], i, "o", color=INK)
        ax.text(r["Q_p90"] + 0.01, i, f"{1/r['Q_p10']:.0f} credits/t at P10  (n={r['n_projects']})", va="center", fontsize=8)
    ax.set_yticks(range(len(rows)), [r["credit_type"] for r in rows])
    ax.set_xlabel("Q = share of an issued credit the corrected model supports\n(bar: P10 to P90; dot: median)")
    ax.set_xlim(0, 1.0)
    ax.set_title("Modeled buyer discount by credit type", loc="left", fontsize=9)
    fig.tight_layout()
    fig.savefig(ROOT / "figures/fig2_buyer_discount.png", dpi=200)


def fig_kenya():
    k = R("kenya_rct.json")
    mc, iv = k["methodology_charcoal"], k["iv"]["ihs_bucket_kg_st"]
    est = -np.expm1(iv["beta"])
    lo, hi = -np.expm1(iv["beta"] + 1.96 * iv["se"]), -np.expm1(iv["beta"] - 1.96 * iv["se"])
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.8, 3.2), gridspec_kw={"width_ratios": [1.2, 1]})
    names = ["Project\nclaims\n(gross)", "Gill-Wiehl\nadjusted\n(gross)", "Gill-Wiehl\nnet of usage,\nstacking", "Kenya RCT\nIV, bucket kg\n(net)"]
    vals = [mc["project_claimed"]["savings_share_median"], mc["gillwiehl_adjusted"]["savings_share_median"],
            mc["gillwiehl_adjusted"]["net_share_before_adoption_median"], est]
    a.bar(range(4), vals, color=[ACCENT, MUTED, MUTED, INK], width=0.6)
    a.errorbar([0], [vals[0]], yerr=[[vals[0] - mc["project_claimed"]["savings_share_p25"]], [mc["project_claimed"]["savings_share_p75"] - vals[0]]], color="k", capsize=3)
    a.errorbar([3], [est], yerr=[[est - lo], [hi - est]], color="k", capsize=3)
    for i, v in enumerate(vals):
        a.text(i + 0.33, v, f"{v:.0%}", ha="left", va="center")
    a.set_xticks(range(4), names, fontsize=7)
    a.set_ylabel("Charcoal saved per stove (share of baseline)")
    a.set_ylim(0, 1)
    a.set_title("Improved charcoal stoves: assumed vs measured", loc="left", fontsize=9)
    st = k["stacking"]
    labs = ["Kept old jiko\n(1 month)", "Kept old jiko\n(1 year)", "Still own\nJikokoa (1 year)"]
    v2 = [st["kept_traditional_jiko_1m"]["share"], st["kept_traditional_jiko_1y"]["share"], st["still_own_jikokoa_1y"]["share"]]
    b.bar(range(3), v2, color=[INK, INK, MUTED], width=0.6)
    for i, v in enumerate(v2):
        b.text(i, v + 0.03, f"{v:.0%}", ha="center")
    b.set_xticks(range(3), labs, fontsize=7)
    b.set_ylim(0, 1.1)
    b.set_title("Stacking among buyers (methodologies: 0%)", loc="left", fontsize=9)
    fig.tight_layout()
    fig.savefig(ROOT / "figures/fig3_kenya_rct.png", dpi=200)


if __name__ == "__main__":
    (ROOT / "figures").mkdir(exist_ok=True)
    fig_decomposition()
    fig_discount()
    fig_kenya()
