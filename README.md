# Cookstove carbon credits: which assumptions drive over-crediting, and what a buyer should discount

**Buyer takeaway.** Before buying cookstove credits, ask for evidence of sustained stove use and for net household
fuel savings measured against a comparison group. In this audit sample the modeled support per credit varies about
38-fold by credit type, so discount by credit type rather than by one market-wide factor. The numbers below are
screening scenarios for due diligence; each purchase still needs project-level checks of additionality, overlapping
claims and monitoring.

![Modeled credits to retire per tonne, by credit type](figures/fig2_buyer_discount.png)

Independent analysis of public data. Part 1 reruns a published audit of cookstove offset projects; Part 2 is my own
modeled extension (decomposition, uncertainty and a buyer-side discount); Part 3 reanalyses a public randomized
experiment run by other researchers in Nairobi and compares it with the fuel-savings and stacking inputs of the audit.

## Findings

1. **Rerun of the audit.** The authors' code and inputs give their headline: the 51 sampled projects were
   over-credited **9.21 times** (published 9.2; the coded interval formula gives 6.90 to 11.52). The audit's 26,774,845 credits mix issued credits with projected annual reductions from design documents
   for projects not yet issuing (ethanol, pellet and one LPG project); about 2,907,602 are supported after their
   corrections. Their recreation of each project's own calculation lands within 10% of the claimed credits per
   stove-day for all 151 project-period-cohort rows (median gap 0.64%).
2. **Decomposition (modeled).** Measured as the share of a credit's claimed reduction that the corrected model
   supports (stove-day weights within a project, credit weights across projects), over-crediting is **7.3 times** at
   expected inputs. Exact Shapley contributions of four assumptions: **x1.39 (17%)** adoption, **x1.38 (16%)** usage,
   **x1.32 (14%)** fNRB and **x1.11 (5%)** stacking. The residual **x2.60 (48%)** is the gap that remains with all four
   at the projects' own values: mainly fuel use, emission factors, charcoal conversion and rebound, plus leakage and
   other-reduction terms in two projects (GS7312, GS2758). The gap to 9.2 is the estimand: the paper averages
   claimed/corrected ratios within a project and inverts the average; I average corrected/claimed shares. Because
   1/x is convex, the average share is at least the inverse of the average ratio (equal only when a project's rows
   agree), so the paper's figure is larger.

   ![Shapley decomposition of modeled over-crediting](figures/fig1_decomposition.png)

3. **Uncertainty (modeled).** Across 10,000 draws the over-crediting factor has median 7.4 and a 5th to 95th
   percentile range of **5.8 to 9.4**. Fixing the adoption draw at its mean reduces the variance of log
   over-crediting by **81%**; usage 15%, stacking 3%, fNRB under 1% (1.7% when one fNRB draw is shared by every
   project). These are one-at-a-time sensitivity indices under the audit's ranges, with one market-wide draw of
   adoption, usage and stacking shared by all projects, so their uncertainty does not diversify across a portfolio.
   fNRB matters through its level (x1.32), not its spread, because the authors' fNRB range is narrow.
4. **Buyer discount (modeled screening scenario).** At the 10th percentile of the modeled distribution, a credit from
   the pooled 51-project portfolio supports 0.112 t, or about **9 credits per modeled tonne**. By credit type this
   ranges from about 1.5 (pellet stoves, 3 projects) to about 58 (CDM improved firewood, 13 projects); GS improved
   charcoal, 18.0M of the 26.8M credits, needs about 7.9 (median supported share 0.154). Pellet and ethanol figures
   rest on projected, not issued, reductions.
5. **Randomized experiment: fuel savings.** In the Nairobi study (1,011 households; stove purchase instrumented by
   a randomly drawn price), buying the improved charcoal stove cut the weight of charcoal ash collected between
   visits, a physical proxy for charcoal use, by about **38%** (IHS coefficient −0.48, SE 0.08, n = 796). Coefficient
   and standard error match the published Table 2, column 5 at reported precision; I report HC1 errors and a
   first-stage F of 481 on this sample. Survey-recalled charcoal spending fell **$1.48 a week** (30% of non-buyers'
   mean) after one month and **$2.63** (42%) after one year; the paper's headline spending results use SMS data.
6. **Assumed vs measured savings (exploratory).** On the 10 rows of 6 Gold Standard improved-charcoal projects present
   in both input tables, project inputs imply a median saving of **42%** (interquartile range 39% to 70%; 56% as the
   median of project means). The audit's adjusted inputs imply **27%** gross and 18% after its usage adjustment; its
   stacking adjustment does not bite because stacking is zero in all of these rows. The Nairobi estimate of 38% lies
   between the adjusted and the project values. The measures differ (ash proxy against fuel-consumption inputs, one
   city and stove against several projects, purchased against distributed stoves), so this is a consistency check,
   not a test of the audit's corrections.
7. **Old stoves are often kept, less often used.** One year after purchase, 57% of responding buyers still had the
   old stove (288 of 507), 48% of those said it still worked (138 of 288), and 25% of those with a working one used it
   weekly or more (34 of 138): about **7% of buyers** (34 of 507) still used the old stove weekly. At one month the
   chain is 76%, 55% and 35% (15% of buyers). 98% still owned the new stove after a year. The 38% is a net effect, so
   it already includes any stacking.

   ![Charcoal savings and old-stove use in the Nairobi experiment](figures/fig3_kenya_rct.png)

**What a buyer can take from this.** (a) Discount by credit type, not one factor for the market. (b) The biggest
lever is the fuel-use and emission-factor bundle; ask for measured fuel savings against a comparison group rather
than default or lab values. (c) Within the model, most of the spread comes from adoption and usage; prefer credits
whose monitoring counts stoves in use (metered or sales-based MRV). (d) Net savings measured by a randomized or
comparison-group design already include stacking; projects that claim gross savings and assume zero stacking need a
measured net saving before purchase.

## Scope and limits

- Part 2 numbers are **modeled**: they inherit the audit's parameter ranges and emission factors, and show which
  assumptions matter under those ranges, not any project's true reductions. Rows with modeled support above one
  claimed tonne offset others in the pooled shares.
- The audit is a sample of 51 projects. Nothing here tests additionality, overlapping claims, leakage or permanence.
- The experiment covers one stove model (Jikokoa) bought at randomized prices by urban Nairobi households, so the IV
  estimate is a local effect for price-responsive buyers. It was designed and run by Berkouwer and Dean; this is a
  reanalysis of their public data. The IHS percentage is approximate.
- Credit totals: the authors' total sums unique amounts, which drops one of two projects with the same total;
  `results/weights_reconciliation.json` lists this and two other weight details (one project with two totals, one
  project in two credit types). The gaps are under 0.4% of the total.

## Method

- **Part 1** (`src/reproduce_gillwiehl.py`) runs the authors' two notebooks (project recreation, then all factors)
  in a scratch copy, after reading them: they use pandas, numpy, scipy, matplotlib and seaborn and read and write
  local spreadsheets. The only changes are the input file name (the repo ships `9_27_23_...` in place of the
  `9_11_23_...` the notebook names), `np.int` to `int`, and dropping notebook magics. The interval is the authors'
  formula as coded.
- **Part 2** (`src/gw_model.py`, `src/decompose.py`) re-implements the all-factors calculation in vectorised form
  (per-row ratios match the authors' within about 1%, the Monte Carlo noise of different random streams) with a
  switch per assumption: adoption, usage, stacking and fNRB can each be set to the project's claimed value or to the
  audit's corrected distribution. Shapley values on log Q split the four switches exactly; "other" is the residual.
  Variance shares fix one input group at its expectation and recompute the variance of log(1/Q).
- **Part 3** (`src/kenya_rct.py`) uses `Visit123_E1_analysis_replication.dta` and the authors' specification:
  2SLS of the outcome on stove purchase, instrumented by the BDM price, with elicited WTP, attention-arm and
  credit-arm dummies and their 11 baseline controls; HC1 standard errors; outcomes winsorised at the 99th
  percentile as in their code. The savings comparison excludes GS447, whose baseline column holds the biomass saved,
  and one GS5642 row without a baseline, and uses the same rows in both input tables.
- Seeds: decomposition 4 (fNRB-common sensitivity 5). Everything rebuilds with `./run_all.sh`; tests in `tests/`.

**Terms.** fNRB: fraction of non-renewable biomass. Adoption: share of distributed stoves in use. Usage: share of
cooking done on the project stove. Stacking: cooking with both the old and the new stove. IHS: inverse hyperbolic
sine. BDM: Becker–DeGroot–Marschak random-price mechanism. WTP: willingness to pay. MRV: monitoring, reporting and
verification.

## Files

| Path | What |
| --- | --- |
| `src/reproduce_gillwiehl.py` | Part 1, writes `results/gw_headline.json`, `gw_rows.csv`, `gw_projects.csv` |
| `src/gw_model.py`, `src/decompose.py` | Part 2, writes `results/decomposition.json` |
| `src/kenya_rct.py` | Part 3, writes `results/kenya_rct.json` |
| `src/reconcile_weights.py` | Credit-total checks, writes `results/weights_reconciliation.json` |
| `src/figures.py` | `figures/fig1_decomposition.png`, `fig2_buyer_discount.png`, `fig3_kenya_rct.png` |
| `data/README.md` | Where to get the two inputs, and their checksums |

Results CSVs contain selected public project fields (IDs, country, stove-days, credit totals) and calculated
results; neither source dataset is redistributed.

## Sources

- Gill-Wiehl, A., Kammen, D. M., & Haya, B. K. (2024). Pervasive over-crediting from cookstove offset
  methodologies. *Nature Sustainability*. doi:10.1038/s41893-023-01259-6.
  Code and inputs: github.com/agillwiehl/GillWiehl_et_al_Pervasive_over_crediting (no licence file).
- Berkouwer, S. B., & Dean, J. T. (2022). Credit, attention, and externalities in the adoption of
  energy-efficient technologies by low-income households. *American Economic Review* 112(10).
  Replication package: openICPSR 166661 (https://www.openicpsr.org/openicpsr/project/166661).
