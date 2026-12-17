"""Render the three buyer-facing figures from the checked-in aggregate results."""
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402
from matplotlib.ticker import PercentFormatter  # noqa: E402
from matplotlib.transforms import blended_transform_factory  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
INK, TEAL, ORANGE = "#162F47", "#00796F", "#B54F2B"
MUTED, RULE, BAND, TRACK, SLATE = "#5B6F80", "#DDE6EB", "#F3F6F8", "#EAF0F3", "#9FB2C1"
TYPE_NAMES = {"pellets": "Pellets", "ethanol": "Ethanol", "gs_lpg": "LPG · GS",
              "gs_imp_charcoal": "Improved charcoal · GS", "gs_imp_firewood": "Improved firewood · GS",
              "gs_simple_firewood": "Simplified firewood · GS", "cdm_imp_charcoal": "Improved charcoal · CDM",
              "cdm_imp_firewood": "Improved firewood · CDM"}
_FONTS = {f.name for f in font_manager.fontManager.ttflist}
FONT = next((f for f in ["Arial", "Liberation Sans"] if f in _FONTS), "DejaVu Sans")  # need a true bold face
plt.rcParams.update({"font.family": FONT, "font.size": 10.5, "text.color": INK, "axes.labelcolor": MUTED,
                     "ytick.color": INK, "xtick.color": MUTED, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.spines.left": False,
                     "axes.spines.bottom": False, "xtick.major.size": 0, "ytick.major.size": 0,
                     "axes.facecolor": "none"})


def read(name):
    return json.loads((ROOT / "results" / name).read_text())


def canvas(height, title, subtitle):
    fig = plt.figure(figsize=(10, height))
    fig.text(.025, 1 - .36 / height, title, fontsize=16.5, weight="bold")
    fig.text(.025, 1 - .66 / height, subtitle, fontsize=10.5, color=MUTED)
    return fig


def finish(fig, name):
    fig.savefig(ROOT / "figures" / name, dpi=175, bbox_inches="tight", pad_inches=.2, facecolor="white")
    plt.close(fig)


def band(fig, y0, h, x0=.02, w=.96):
    fig.patches.append(Rectangle((x0, y0), w, h, transform=fig.transFigure, fc=BAND, ec="none", zorder=-1))


def chip(fig, x, y, text, color, size=11):
    t = fig.text(x, y, text, color="white", weight="bold", fontsize=size, va="center",
                 bbox=dict(boxstyle="round,pad=0.38,rounding_size=0.45", fc=color, ec="none"))
    r = fig.canvas.get_renderer()
    return x + t.get_window_extent(r).width / fig.bbox.width


def word(fig, x, y, text, **kw):
    t = fig.text(x, y, text, va="center", **kw)
    return x + t.get_window_extent(fig.canvas.get_renderer()).width / fig.bbox.width


def fig_decomposition():
    p = read("decomposition.json")["point"]
    keys = ["other", "adoption", "usage", "fnrb", "stacking"]
    names = {"other": "Other model differences", "adoption": "Adoption", "usage": "Usage", "fnrb": "fNRB",
             "stacking": "Stacking"}
    notes = {"other": "residual: fuel use, emission factors, other terms", "adoption": "share of distributed stoves in use",
             "usage": "share of cooking on the new stove", "fnrb": "non-renewable share of biomass",
             "stacking": "continued use of both stove types"}
    total = p["over_crediting_at_expected_inputs"]
    H = 5.3
    n_proj = read("gw_headline.json")["n_projects"]
    fig = canvas(H, f"Decomposing {total:.1f}-fold modeled over-crediting",
                 f"Shares of log over-crediting across {n_proj} audited projects. Four exact Shapley contributions, shown apart from the residual.")
    y = 1 - 1.12 / H
    x = .025
    for i, k in enumerate(keys):
        x = chip(fig, x, y, f"{p['factor_multipliers'][k]:.2f}", ORANGE if k == "other" else TEAL)
        x = word(fig, x + .008, y, "×" if i < len(keys) - 1 else "≈", fontsize=13, color=MUTED) + .01
    chip(fig, x, y, f"{total:.1f}× over-crediting", INK, size=11.5)

    ax = fig.add_axes([.30, .04, .50, .69])
    lab = blended_transform_factory(fig.transFigure, ax.transData)
    top = .6
    for i, k in enumerate(keys[::-1]):
        s, m = p["log_shares"][k], p["factor_multipliers"][k]
        color = ORANGE if k == "other" else TEAL
        ax.barh(i, top + .02, height=.58, color=TRACK)
        ax.barh(i, s, height=.58, color=color)
        inside = s > .3
        ax.text(s - .012 if inside else s + .012, i, f"{m:.2f}×", va="center", weight="bold", fontsize=12,
                ha="right" if inside else "left", color="white" if inside else INK)
        ax.text(s + .012 if inside else s + .097, i, f"{s:.0%}", va="center", color=MUTED, fontsize=9.5)
        fig.text(.285, i + .04, names[k], transform=lab, ha="right", va="bottom", weight="bold", fontsize=11)
        fig.text(.285, i - .04, notes[k], transform=lab, ha="right", va="top", color=MUTED, fontsize=9)
    ax.set_xlim(0, top + .02)
    ax.set_ylim(-.55, len(keys) - .45)
    ax.set_xticks([])
    ax.set_yticks([])
    finish(fig, "fig1_decomposition.png")


def fig_discount():
    rows = sorted(read("decomposition.json")["by_type"], key=lambda r: r["Q_p10"])
    H = 6.1
    fig = canvas(H, "Modeled support per credit by stove type",
                 "Share of each credit's claimed reduction supported by the model. Screening scenario, not a purchase rule.")
    lx = .025
    lx = word(fig, lx, 1 - 1.0 / H, "●", color=TEAL, fontsize=12) + .005
    lx = word(fig, lx, 1 - 1.0 / H, "Monitoring records only", color=INK, fontsize=10) + .03
    lx = word(fig, lx, 1 - 1.0 / H, "●", color=ORANGE, fontsize=12) + .005
    lx = word(fig, lx, 1 - 1.0 / H, "Includes design-stage projections", color=INK, fontsize=10) + .03
    fig.add_artist(Line2D([lx, lx + .025], [1 - 1.0 / H] * 2, color=SLATE, lw=5, alpha=.6, solid_capstyle="round"))
    lx += .033
    word(fig, lx, 1 - 1.0 / H, "10th–90th percentile, dot = median", color=MUTED, fontsize=10)

    y0, h = .17, .58
    ax = fig.add_axes([.27, y0, .42, h])
    n = len(rows)
    for i, r in enumerate(rows):
        yy = y0 + h * i / n
        if i % 2 == 0:
            band(fig, yy, h / n)
        color = ORANGE if r["n_design"] else TEAL
        ax.plot([r["Q_p10"], r["Q_p90"]], [i, i], color=color, lw=5, alpha=.35, solid_capstyle="round")
        ax.plot(r["Q_p50"], i, "o", ms=8, color=color, mec="white", mew=1.5)
        mid = yy + h / n / 2
        fig.text(.80, mid, f'{r["credits_per_tonne_at_p10"]:.2f}', ha="right", va="center", weight="bold", fontsize=12.5,
                 color=color)
        fig.text(.89, mid, str(r["n_projects"]), ha="right", va="center", color=MUTED)
        fig.text(.975, mid, str(r["n_design"]) if r["n_design"] else "–", ha="right", va="center", color=MUTED)
    hy = y0 + h + .012
    for x, label, ha in [(.025, "Stove type", "left"), (.27, "Modeled support per credit", "left"),
                         (.80, "Nominal credits\nper modeled tonne", "right"), (.89, "Projects", "right"),
                         (.975, "Projects with\nprojections", "right")]:
        fig.text(x, hy, label, ha=ha, va="bottom", color=MUTED, fontsize=9.5, weight="bold")
    ax.set_yticks(range(n), [TYPE_NAMES[r["credit_type"]] for r in rows], fontsize=10.5)
    ax.tick_params(axis="y", pad=10)
    ax.set_xlim(0, .8)
    ax.set_ylim(-.5, n - .5)
    ax.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    ax.set_xticks([0, .2, .4, .6, .8])
    ax.set_axisbelow(True)
    ax.grid(axis="x", color=RULE, lw=.8)
    fig.text(.025, .055, "Nominal credits per modeled tonne = 1 / (10th-percentile support). A mixed project counts in both "
             "categories; its weight is split by stove-days.", fontsize=9.3, color=MUTED)
    finish(fig, "fig2_buyer_discount.png")


def fig_kenya():
    k = read("kenya_rct.json")
    mc, ash, old = k["methodology_charcoal"], k["ash"], k["stacking"]["1y"]
    claim, adj = mc["project_claimed"], mc["gillwiehl_adjusted"]
    H = 6.0
    fig = canvas(H, "Comparing project assumptions with household evidence",
                 "Exploratory: project fuel inputs and measured charcoal ash capture different outcomes.")

    fig.text(.025, .775, "Estimated charcoal savings and ash reduction", weight="bold", fontsize=12.5)
    ax = fig.add_axes([.215, .10, .30, .62])
    rows = [(5.0, "Project inputs", claim["savings_share_median"], claim["savings_share_p25"], claim["savings_share_p75"], TEAL),
            (4.0, "Audit-adjusted inputs", adj["savings_share_median"], adj["savings_share_p25"], adj["savings_share_p75"], TEAL),
            (3.0, "After usage adjustment", adj["net_of_usage_median"], adj["net_of_usage_p25"], adj["net_of_usage_p75"], TEAL)]
    lo, hi = ash["approx_95_interval"]
    rows.append((0.9, "Ash weight (IV estimate)", ash["approx_reduction"], lo, hi, ORANGE))
    for y, _, v, a, b, c in rows:
        ax.plot([a, b], [y, y], color=c, lw=5, alpha=.3, solid_capstyle="round")
        ax.plot(v, y, "D" if c == ORANGE else "o", ms=9, color=c, mec="white", mew=1.5)
        ax.text(v, y + .36, f"{v:.0%}", ha="center", weight="bold", fontsize=11.5, color=c)
    ax.set_yticks([r[0] for r in rows], [r[1] for r in rows], fontsize=10.5)
    ax.tick_params(axis="y", pad=10)
    lab = blended_transform_factory(fig.transFigure, ax.transData)
    fig.text(.025, 5.85, f"PROJECT RECORDS · {claim['n_rows']} matched rows, {claim['n_projects']} GS projects · median, IQR",
             transform=lab, fontsize=8.5, color=MUTED, weight="bold", va="center")
    fig.text(.025, 1.75, f"NAIROBI EXPERIMENT · n = {k['iv']['ihs_bucket_kg_st']['n']} · estimate, approx. 95% interval",
             transform=lab, fontsize=8.5, color=MUTED, weight="bold", va="center")
    ax.axhline(2.2, color=SLATE, lw=1, ls=(0, (4, 3)), xmin=-.63, clip_on=False)
    ax.set_xlim(0, .8)
    ax.set_ylim(.35, 6.25)
    ax.set_xticks([0, .2, .4, .6, .8])
    ax.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    ax.set_axisbelow(True)
    ax.grid(axis="x", color=RULE, lw=.8)

    fig.text(.60, .775, "Traditional stove a year after purchase", weight="bold", fontsize=12.5)
    bx = fig.add_axes([.60, .10, .375, .62])
    base = old["owns_jikokoa"]["count"]
    steps = [("Still own the Jikokoa", base, f"{base} of {old['owns_jikokoa']['n']} returning buyers", None),
             ("Kept a traditional stove", old["kept_given_owner"]["count"], None, old["kept_given_owner"]),
             ("Traditional stove still works", old["working_given_kept"]["count"], None, old["working_given_kept"]),
             ("Used it at least weekly", old["weekly_given_working"]["count"], None, old["weekly_given_working"])]
    for j, (label, cnt, text, item) in enumerate(steps):
        y = len(steps) - 1 - j
        last = j == len(steps) - 1
        bx.barh(y, 1, height=.42, color=TRACK)
        bx.barh(y, cnt / base, height=.42, color=TEAL if last else SLATE)
        bx.text(0, y + .36, label, fontsize=10.5, weight="bold" if last else "normal", va="bottom")
        right = text or f"{cnt} · {item['share']:.0%} of row above"
        bx.text(1, y + .36, right, ha="right", va="bottom", fontsize=9.5, color=TEAL if last else MUTED,
                weight="bold" if last else "normal")
    week = old["weekly_given_owner"]
    bx.text(0, -.62, f"{week['share']:.1%} of Jikokoa owners ({week['count']} of {week['n']})",
            fontsize=11, color=TEAL, weight="bold", va="center")
    bx.text(0, -.98, "reported using a traditional stove at least weekly.", fontsize=10, color=TEAL, va="center")
    bx.text(0, -1.38, f"Bars: share of all {base} owners. Percentages: share of the row above.", fontsize=8.8,
            color=MUTED, va="center")
    bx.set_xlim(0, 1)
    bx.set_ylim(-1.6, len(steps) - .25)
    bx.set_xticks([])
    bx.set_yticks([])
    finish(fig, "fig3_kenya_rct.png")


if __name__ == "__main__":
    (ROOT / "figures").mkdir(exist_ok=True)
    fig_decomposition()
    fig_discount()
    fig_kenya()
