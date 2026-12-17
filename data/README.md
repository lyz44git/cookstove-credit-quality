# Data

Neither input is redistributed here (neither states a licence). `data/raw/` and `data/work/` are git-ignored.
Download both, place them as below, check the hashes, then run `./run_all.sh` from the project root.

## 1. Gill-Wiehl, Kammen & Haya (2024): code and project inputs

```bash
git clone https://github.com/agillwiehl/GillWiehl_et_al_Pervasive_over_crediting data/raw/gillwiehl_repo
git -C data/raw/gillwiehl_repo checkout 36ef87d8141559b0ba28fab4fd4dafb66ecfce76
```

Commit used: `36ef87d8141559b0ba28fab4fd4dafb66ecfce76` (2023-12-12). SHA-256 of the files read:

| File | SHA-256 |
| --- | --- |
| `9_27_23_python_inputs_charc_firewood_baseline_adjusted_gillwiehl_et_al.xlsx` | `b8a84b2bfb7da2a7a67409973f9f87725513d9f9c48f54bb3a4deb616bae105b` |
| `9_27_23_python_inputs_project_recreation_gillwiehl_et_al.xlsx` | `04e765f4c855433b14606751f2b805b73b0dd93d240018be2cc945bc087dfc51` |
| `Gill-Wiehl_et_al_project_recreation.ipynb` | `4ca412763f6aab91827dd12cb47e188f4d72b1905f3f1e50136e0cd1a138bce6` |
| `Gill-Wiehl_et_al_Figure_3a_all_factors.ipynb` | `c4ffed9f4c75671da9dc9f88532b78eeaa4cf1416d77a19b73b646b68b92117a` |

The clone is never modified: `src/reproduce_gillwiehl.py` copies the spreadsheets to `data/work/gw_run/`.

## 2. Berkouwer & Dean (2022, AER): replication package

openICPSR project 166661, version V1 (free account needed): https://www.openicpsr.org/openicpsr/project/166661
Download `166661-V1.zip` to `data/raw/kenya_stove_166661/` and unzip into `unzipped/` there.

| File | SHA-256 |
| --- | --- |
| `166661-V1.zip` | `2e014c0e2cd6e86430eefe93f755f84314433f15677e40f36e53de475f5062c6` |
| `unzipped/Data/Clean/Visit123_E1_analysis_replication.dta` | `a752ec94ee1baa5385c4a4a108b796505935932f6878015fd4f144c81294dc75` |

The package README notes that a few figures depend on personally identifying data and cannot be replicated; none
of them are used here.

## 3. Not used

The Berkeley Carbon Trading Project Voluntary Registry Offsets Database (CC BY 4.0) would add market-wide issuance
by methodology. It was optional in the brief and is not used: every number here comes from the two sources above.

## Software

Python 3.13.9, numpy 2.1.3, pandas 2.2.3, matplotlib 3.10.0, pyreadstat 1.3.5 (see `requirements.txt`).
