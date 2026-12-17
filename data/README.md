# Data

The original workbooks, notebooks and household files are omitted. `data/raw/` and `data/work/` are git-ignored.
From the checkout root, install the tested versions in an isolated environment.
Use CPython 3.13 (tested with 3.13.9) and Bash.

```bash
python3.13 -m venv data/work/venv
data/work/venv/bin/python3 -m pip install -r requirements.txt
```

Obtain both input packages below, then run `./run_all.sh`. The script prefers this local
environment. Set `PYTHON` to an interpreter path to override it. It verifies the files
it reads against the hashes below before executing notebook code. The ZIP itself is optional
after extraction. If present its hash is also checked. Do not commit either dataset.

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
| `9_29_23_df_v8_with_stove_extrap_vcm_final.xlsx` | `0bfb732baa78ad455b9befd5ce049251e8ce3bb5d21e306e44cad792fd26a69c` |

The last workbook is used only to cross-check the audit weights against the authors'
May 2023 issuance column. The full sample and the authors' notebooks remain unchanged.
The analysis reads the pinned clone without modifying it. `src/reproduce_gillwiehl.py` runs the spreadsheets in temporary storage under `data/work/` and retains `gw_run/VERS.xlsx`.

## 2. Berkouwer & Dean (2022, AER): replication package

openICPSR project 166661, version V1 (free account needed): https://www.openicpsr.org/openicpsr/project/166661
Download `166661-V1.zip` to `data/raw/kenya_stove_166661/` and unzip into `unzipped/` there.

| File | SHA-256 |
| --- | --- |
| `166661-V1.zip` | `2e014c0e2cd6e86430eefe93f755f84314433f15677e40f36e53de475f5062c6` |
| `unzipped/Data/Clean/Visit123_E1_analysis_replication.dta` | `a752ec94ee1baa5385c4a4a108b796505935932f6878015fd4f144c81294dc75` |
| `unzipped/Data/Clean/Visit123_analysis_replication_noPII.dta` | `9f277fee2967f62c6872c8e71b00ff5b360adda936f8b184c4d17e2a9dddb105` |

The authors' `Do/Tables.do` uses the visit file for the ash regression. The analysis matches
its ash variables and controls by respondent against the combined endline file before estimation.

The package README notes that a few figures depend on personally identifying data and cannot be replicated; none
of them are used here.

Extract the archive with the following command if needed.

```bash
unzip data/raw/kenya_stove_166661/166661-V1.zip -d data/raw/kenya_stove_166661/unzipped
```

The script expects `Data/Clean/` directly inside `unzipped/`. The package contains
Stata scripts and questionnaires for inspection. Running this analysis requires Python only.
