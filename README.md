# Cookstove carbon credits: which assumptions drive over-crediting, and what a buyer should discount

Independent analysis of public data. Part 1 reproduces a published audit of cookstove offset projects; Part 2 is my own
modeled extension (decomposition, uncertainty and a buyer-side discount); Part 3 reanalyses a public randomized
experiment run by other researchers in Nairobi to check the fuel-savings and stove-stacking assumptions against
measured behaviour.

## Findings

1. **Reproduction.** The authors' code and inputs give the published headline: the 51 sampled projects were
   over-credited **9.21 times** (their interval formula: 6.90 to 11.52). Of 26,774,845 verified credits, about
   2,907,602 are supported after their corrections. Their recreation of each project's own credit calculation
   lands within 10% of the issued credits per stove-day for all 151 project-period-cohort rows (median gap 0.64%).
2. **Decomposition (modeled).** Measured as the share of an issued credit that the corrected model supports,
   weighted by credits issued, over-crediting is **7.3 times** at expected inputs. An exact Shapley split of its
   logarithm attributes **x2.60 (48%)** to fuel use, emission factors, charcoal conversion and rebound together,
   **x1.39 (17%)** to adoption, **x1.38 (16%)** to usage, **x1.32 (14%)** to fNRB and **x1.11 (5%)** to stacking.
   The gap to 9.2 is the estimand: the paper averages claimed/corrected ratios within a project, I average
   corrected/claimed shares (the quantity a credit holder owns); by Jensen's inequality the first is larger.
3. **Uncertainty (modeled).** Across 10,000 draws the over-crediting factor has median 7.4 and a 5th to 95th
   percentile range of **5.8 to 9.4**. Fixing the adoption draw at its mean removes **81%** of that variance; usage
   15%, stacking 3%, fNRB under 1% (1.7% even when one fNRB draw is shared by every project). fNRB matters through
   its level (x1.32), not its spread, because the authors' fNRB range is narrow (their minimum to 1.1x their
   expected value). The uncertainty a buyer faces is mostly about how many distributed stoves are in use.
4. **Buyer discount (modeled).** At the 10th percentile, a pooled credit supports 0.112 t, so a buyer wanting 90%
   confidence of one real tonne would retire about **9 credits**. By credit type this ranges from about 1.5 credits
   (metered pellets, 3 projects) to about 58 (CDM improved firewood, 13 projects); GS improved charcoal, which is
   18.0M of the 26.8M credits, needs about 8 (median supported share 0.154).
5. **Randomized experiment: fuel savings.** In the Nairobi study (1,011 households; stove purchase instrumented by
   a randomly drawn price), buying the improved charcoal stove cut bucket-weighed charcoal use by **38%**
   (IHS coefficient -0.48, SE 0.08, n = 796; first-stage F = 481), identical to the authors' published Table 2,
   column 5. Survey-reported charcoal spending fell **$1.48 a week** (SE 0.34; 30% of non-buyers' mean) after one
   month and **$2.63** (SE 0.44; 42%) after one year.
6. **Assumed vs measured savings.** The 7 Gold Standard improved-charcoal projects claim a median **56%** saving
   (interquartile range 40% to 81%) with usage set to 100% and stacking to 0. The claim is about 1.5 times the measured 38%, but the measured saving is **above** the 20% the audit's corrected chain implies for the same credit type before
   adoption (27% gross times its usage and stacking haircuts). For this stove, sold at a price rather than given away,
   the audit's usage and stacking corrections look too severe; this cuts against part of its correction and is
   reported, not dropped.
7. **Stacking is common but does not erase savings.** Among buyers, **76%** still had the old stove after one month
   and **57%** after one year; 98% still owned the new stove after a year. Of buyers asked how often they used the
   old stove, 35% used it weekly or more at one month (22% daily, n = 226) and 25% at one year (n = 138). The 38%
   saving is net of this stacking, so the methodological default of zero stacking is wrong in sign but a
   measured net saving already prices it in.

**What a buyer can take from this.** (a) Discount by credit type, not one factor for the market. (b) The biggest
lever is the fuel-use and emission-factor bundle; ask for measured fuel savings against a comparison group rather
than default or lab values. (c) Most remaining uncertainty is adoption and usage; pay for credits whose monitoring
counts stoves in use (metered or sales-based MRV), which is where the pellet projects sit. (d) Net savings measured
by a randomized or comparison-group design already include stacking; projects that claim gross savings and assume
zero stacking need a measured net saving before purchase.

## Scope and limits

- Part 2 numbers are **modeled**: they inherit the audit's parameter ranges (triangular distributions from the
  literature) and its emission factors. They show which assumptions matter under those ranges; they are not
  independent estimates of any project's true reductions.
- The audit covers 51 projects that issued 26.8M credits; it is a sample of the market, not the market.
- The experiment covers one stove model (Jikokoa) bought at randomized prices by urban Nairobi households. The
  IV estimate is a local average effect for households whose purchase responded to price. Projects that give stoves
  away, use other stoves or serve rural firewood users may differ. The experiment was designed and run by
  Berkouwer and Dean; this is a reanalysis of their public data.
- Survey "kg per month" in the experiment data is spending converted to kg (its percentage effect equals the
  spending effect exactly), so only the bucket weights are a physical measurement and they are the headline.
- Stacking shares are descriptive among buyers (who chose to buy); usage frequencies were asked of a subset.
- Nothing here measures fNRB, leakage or permanence directly.

## Method

- **Part 1** (`src/reproduce_gillwiehl.py`) runs the authors' two notebooks (project recreation, then all
  factors) in a scratch copy, after reading them: they use pandas and numpy only and read and write local
  spreadsheets. The only changes are the input file name (the repo ships `9_27_23_...` in place of the
  `9_11_23_...` the notebook names), `np.int` to `int`, and dropping notebook magics.
- **Part 2** (`src/gw_model.py`, `src/decompose.py`) re-implements the all-factors calculation in vectorised form
  (per-row ratios match the authors' within 1%, the Monte Carlo noise of different random streams) with a switch
  per assumption: adoption, usage, stacking and fNRB can each be set to the project's claimed value or to the
  audit's corrected distribution. "Other" is the gap between the project's own credit and the corrected model run
  with all four switches at the project's values. Shapley values on log Q split the rest exactly. Variance shares
  fix one input group at its expectation and recompute the variance of log(1/Q).
- **Part 3** (`src/kenya_rct.py`) uses `Visit123_E1_analysis_replication.dta` and the authors' specification:
  2SLS of the outcome on stove purchase, instrumented by the BDM price, with elicited WTP, attention-arm and
  credit-arm dummies and their 11 baseline controls; HC1 standard errors; outcomes winsorised at the 99th
  percentile as in their code.
- Seeds: decomposition 4 (fNRB-common sensitivity 5). Everything rebuilds with `./run_all.sh`; tests in `tests/`.

## Files

| Path | What |
| --- | --- |
| `src/reproduce_gillwiehl.py` | Part 1, writes `results/gw_headline.json`, `gw_rows.csv`, `gw_projects.csv` |
| `src/gw_model.py`, `src/decompose.py` | Part 2, writes `results/decomposition.json` |
| `src/kenya_rct.py` | Part 3, writes `results/kenya_rct.json` |
| `src/figures.py` | `figures/fig1_decomposition.png`, `fig2_buyer_discount.png`, `fig3_kenya_rct.png` |
| `data/README.md` | Where to get the two inputs, and their checksums |

Results CSVs contain only derived numbers (ratios and totals per project); neither source dataset is redistributed.

## Sources

- Gill-Wiehl, A., Kammen, D. M., & Haya, B. K. (2024). Pervasive over-crediting from cookstove offset
  methodologies. *Nature Sustainability*. doi:10.1038/s41893-023-01259-6.
  Code and inputs: github.com/agillwiehl/GillWiehl_et_al_Pervasive_over_crediting (no licence file).
- Berkouwer, S. B., & Dean, J. T. (2022). Credit, attention, and externalities in the adoption of
  energy-efficient technologies by low-income households. *American Economic Review* 112(10).
  Replication package: openICPSR 166661.
