"""Render the three buyer-facing figures from the checked-in aggregate results."""
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import PercentFormatter

ROOT = Path(__file__).resolve().parents[1]
INK, TEAL, ORANGE = "#162F47", "#00796F", "#B54F2B"
MUTED, RULE = "#52677A", "#DDE6EB"
TYPE_NAMES = {"pellets": "Pellets", "ethanol": "Ethanol", "gs_lpg": "LPG · GS",
              "gs_imp_charcoal": "Improved charcoal · GS", "gs_imp_firewood": "Improved firewood · GS",
              "gs_simple_firewood": "Simplified firewood · GS", "cdm_imp_charcoal": "Improved charcoal · CDM",
              "cdm_imp_firewood": "Improved firewood · CDM"}
plt.rcParams.update({"font.size": 10, "text.color": INK, "axes.labelcolor": MUTED,
                     "ytick.color": INK, "xtick.color": MUTED, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.spines.left": False,
                     "axes.spines.bottom": False, "xtick.major.size": 0, "ytick.major.size": 0})


def read(name):
    return json.loads((ROOT / "results" / name).read_text())


def canvas(height, title, subtitle):
    fig = plt.figure(figsize=(10, height))
    fig.text(.025, 1 - .33 / height, title, fontsize=15, weight="bold")
    fig.text(.025, 1 - .60 / height, subtitle, fontsize=10, color=MUTED)
    return fig


def finish(fig, name):
    fig.savefig(ROOT / "figures" / name, dpi=175, bbox_inches="tight", pad_inches=.16)
    plt.close(fig)


def grid(ax):
    ax.set_axisbelow(True)
    ax.grid(axis="x", color=RULE)
    ax.tick_params(axis="y", pad=9)


def fig_decomposition():
    p = read("decomposition.json")["point"]
    keys = ["other", "adoption", "usage", "fnrb", "stacking"]
    labels = ["Residual model gap", "Adoption", "Usage", "fNRB", "Stacking"]
    total = p["over_crediting_at_expected_inputs"]
    fig = canvas(4.35, f"Where the modeled {total:.1f}× over-crediting comes from",
                 "Bars show shares of log over-crediting. Multiply the factors to recover the total.")
    ax = fig.add_axes([.235, .19, .72, .61])
    grid(ax)
    for i, key in enumerate(keys[::-1]):
        x, m = p["log_shares"][key], p["factor_multipliers"][key]
        ax.barh(i, x, height=.54, color=ORANGE if key == "other" else TEAL)
        ax.text(x + .012, i, f"{x:.0%}   ·   {m:.2f}×", va="center", weight="bold")
    ax.set_yticks(range(len(keys)), labels[::-1])
    ax.set_xlim(0, .64)
    ax.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    fig.text(.025, .033, "Teal bars are Shapley contributions. The residual includes fuel inputs, emission factors and other changes.",
             color=MUTED, fontsize=9.5)
    finish(fig, "fig1_decomposition.png")


def fig_discount():
    rows = sorted(read("decomposition.json")["by_type"], key=lambda r: r["Q_p10"])
    fig = canvas(5.5, "How much of a nominal credit does the model support?",
                 "Each line spans the 10th to 90th percentiles. The dot marks the median. The ratio uses the low end.")
    ax = fig.add_axes([.26, .245, .39, .51])
    grid(ax)
    for i, r in enumerate(rows):
        color = ORANGE if r["n_design"] else TEAL
        ax.plot([r["Q_p10"], r["Q_p90"]], [i, i], color=color, lw=4, alpha=.62, solid_capstyle="round")
        ax.plot(r["Q_p50"], i, "o", ms=6, color=color)
        for x, text in [(.77, f'{r["credits_per_tonne_at_p10"]:.2f}'), (.87, str(r["n_projects"])),
                        (.97, str(r["n_design"]))]:
            fig.text(x, .245 + .51 * (i+.5) / len(rows), text, ha="right", va="center",
                     color=INK if x == .77 else MUTED, weight="bold" if x == .77 else "normal")
    for x, label in [(.025, "Stove type"), (.26, "Modeled support"), (.77, "Credits per\ntCO₂e"), (.87, "Projects"), (.97, "Of which\ndesigns")]:
        fig.text(x, .785, label, ha="left" if x < .7 else "right", color=MUTED, fontsize=9, weight="bold")
    ax.set_yticks(range(len(rows)), [TYPE_NAMES[r["credit_type"]] for r in rows])
    ax.set_xlim(0, .8)
    ax.set_ylim(-.5, len(rows)-.5)
    ax.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    fig.text(.025, .12, "Orange marks types with design estimates. A mixed project counts in both types, with its weight split by stove-days.",
             fontsize=9.3, color=MUTED)
    fig.text(.025, .06, "Credits per modeled tonne = reciprocal of 10th-percentile support. Use for screening only.",
             fontsize=9.3, color=MUTED)
    finish(fig, "fig2_buyer_discount.png")


def fig_kenya():
    k = read("kenya_rct.json")
    mc, ash, old = k["methodology_charcoal"], k["ash"], k["stacking"]["1y"]
    claim, adj = mc["project_claimed"], mc["gillwiehl_adjusted"]
    fig = canvas(5.8, "Project assumptions and household evidence",
                 "Charcoal input ratios and the Nairobi ash estimate measure different outcomes in different populations.")
    fig.text(.025, .79, "Charcoal savings in project records", weight="bold", fontsize=11)
    fig.text(.025, .74, f'{claim["n_rows"]} matched records across {claim["n_projects"]} projects · median and interquartile range',
             color=MUTED, fontsize=9)
    ax = fig.add_axes([.205, .426, .29, .28])
    grid(ax)
    for y, x in [(2, claim), (1, adj)]:
        ax.plot([x["savings_share_p25"], x["savings_share_p75"]], [y, y], lw=3, color=RULE)
    ax.plot([adj["net_of_usage_p25"], adj["net_of_usage_p75"]], [0, 0], lw=3, color=RULE)
    for y, val in enumerate([adj["net_of_usage_median"], adj["savings_share_median"], claim["savings_share_median"]]):
        ax.plot(val, y, "o", ms=8, color=TEAL)
        ax.text(val, y+.26, f"{val:.0%}", ha="center", weight="bold")
    ax.set_yticks(range(3), ["After usage adjustment", "Audit-adjusted", "Claimed"])
    ax.set_ylim(-.5, 2.75)
    ax.set_xlim(0, .8)
    ax.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    fig.text(.025, .30, "Nairobi experiment   /   Household ash weight", weight="bold", fontsize=11)
    fig.text(.025, .22, f'≈ {ash["approx_reduction"]:.0%} lower', color=ORANGE, weight="bold", fontsize=15)
    low, high = ash["approx_95_interval"]
    fig.text(.025, .145, f'Approximate 95% interval   {low:.0%}–{high:.0%}    ·    IV sample   {k["iv"]["ihs_bucket_kg_st"]["n"]}')
    fig.text(.025, .083, "The IHS conversion depends on the weight unit.", color=MUTED, fontsize=9)
    fig.text(.56, .79, "Traditional stove use after a year", weight="bold", fontsize=11)
    n = old["owns_jikokoa"]["count"]
    fig.text(.56, .74, f"{n} returning buyers who still owned a Jikokoa", color=MUTED, fontsize=9)
    for j, (key, label) in enumerate([
            ("kept_given_owner", "Kept a traditional stove"),
            ("working_given_kept", "Of those, had a working stove"),
            ("weekly_given_working", "Of those, used it at least weekly")]):
        item = old[key]
        y = .64 - j * .135
        fig.text(.56, y, label, fontsize=9.6)
        fig.text(.97, y, f'{item["share"]:.0%}', weight="bold", ha="right")
        fig.text(.56, y-.048, f'{item["count"]} of {item["n"]}', color=MUTED, fontsize=9)
    week = old["weekly_given_owner"]
    fig.text(.56, .205, f'{week["count"]} of {week["n"]}  ·  {week["share"]:.1%}', weight="bold", fontsize=15, color=TEAL)
    fig.text(.56, .14, "reported at least weekly traditional stove use.", fontsize=9.5)
    fig.text(.56, .083, "Each percentage describes a group of households.", color=MUTED, fontsize=9)
    finish(fig, "fig3_kenya_rct.png")


if __name__ == "__main__":
    (ROOT / "figures").mkdir(exist_ok=True)
    fig_decomposition()
    fig_discount()
    fig_kenya()
