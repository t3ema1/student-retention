# Student retention: who drops out, and who should support staff call this week?

This project asks when students drop out of online university courses, and whether a short weekly call list can reach them in time. It uses the Open University Learning Analytics Dataset (32,593 course enrolments, 22 course runs), PostgreSQL, dbt, Python and Power BI.

![checks](https://github.com/t3ema1/student-retention/actions/workflows/checks.yml/badge.svg)

## What I found

Full write-up with charts: [reports/findings.md](reports/findings.md).

- 39.5% of the 29,496 students still enrolled after day 0 dropped out (11,642). 4,575 of them never withdrew formally. They went silent, so the official withdrawal figure misses them.
- Two in three dropouts (7,751) had already handed in an assignment. Students keep leaving until about week 25.
- A missed first assignment is the strongest early sign. 3,274 students were flagged, and 84% of them dropped out, against 29% of the others. It finds only 28% of future dropouts, and often late.
- After 28 or more silent days, 75.3% of students are never seen again. So the weekly list takes only students seen in the last 14 days.
- A simple rule picks 5% of each course run each week (missed the latest assignment first, then the fewest active days). It reaches 41% of future dropouts (4,227 of 10,274) while they are still active. A logistic regression gains only 1 to 3 points.
- Contact data does not exist, so the list's effect is untested. An A/B test with 3,122 students (1,561 per group) could detect a cut in dropout from 49% to 44%. See [docs/ab_test_plan.md](docs/ab_test_plan.md).

## The dashboard

The Power BI project is in [powerbi/](powerbi/). Open `powerbi/StudentRetention.pbip` with Power BI Desktop. It reads the `reporting` schema in PostgreSQL.

**1. Overview.** How many students are lost, and where?
![Overview](reports/dashboard/1_overview.png)

**2. Who is at risk.** Which groups and early signs go with dropout?
![Who is at risk](reports/dashboard/2_who_is_at_risk.png)

**3. Weekly contact list.** Which students should staff call this week?
![Weekly contact list](reports/dashboard/3_weekly_contact_list.png)

**4. Does the list work.** Looking back, how many listed students did we reach in time?
![Does the list work](reports/dashboard/4_does_the_list_work.png)

## How it is built

```mermaid
flowchart LR
    A[raw] --> B[staging] --> C[intermediate] --> D[marts] --> E[reporting] --> F[Power BI]
```

- **raw:** the seven OULAD CSV files, loaded as text by `src/load_raw.py`.
- **staging:** views that clean and type each table.
- **intermediate:** one row per enrolment and per day of activity.
- **marts:** funnel, retention, early signs, weekly signals and the weekly contact list.
- **reporting:** a star schema (`rpt_dim_*` and `rpt_fct_*`) built for Power BI.
- **Power BI:** a semantic model with 8 tables and 42 measures, and a 4-page report.

Checks: `dbt build` runs 115 tests. They include custom tests that signals use only the past and that the contact list follows its rule. Two scripts check Power BI: `powerbi/check_model.py` compares the model with the database, and `powerbi/check_report.py` checks the report files against the model. GitHub Actions runs all of this on every push (see the badge above).

## Decisions

- [docs/decision_log.md](docs/decision_log.md) records each choice that changes a number, the options not chosen, and why.
- [docs/ab_test_plan.md](docs/ab_test_plan.md) is the plan to test whether contacting listed students helps.

## Limits

- The group and early-sign results are links, not causes.
- The data has no contact records, so the contact list's effect is untested.
- The courses are anonymised, so differences between courses cannot be explained.
- The data covers 2013 and 2014 at one distance-learning university.
- Silent quitting is inferred from inactivity, not recorded.

## Run it yourself

You need Python 3.12 and PostgreSQL. The project was developed on PostgreSQL 18.

Windows PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env      # then fill in PGPASSWORD (and the other lines if needed)
```

bash:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env             # then fill in PGPASSWORD (and the other lines if needed)
```

Then the same commands on both:

```
python src/download_data.py        # downloads OULAD and checks its SHA256
python src/load_raw.py             # creates the database if missing, loads schema raw
python src/run_dbt.py build        # builds all models and runs the 115 tests
python src/group_effects.py        # needed for figure 4
python src/list_size_options.py    # needed for figure 7
python src/make_figures.py         # writes reports/figures
python powerbi/check_model.py
python powerbi/check_report.py
```

Other scripts: `src/profile_raw.py` and `src/decision_options.py` (take `data/raw/oulad` as an argument) support the early decisions. `src/compare_list_options.py` and `src/ab_test_plan.py` produce the numbers in findings 7 and 8.

## Repository map

| Folder | Contents |
|---|---|
| `src/` | Python scripts: download, load, analysis, figures |
| `dbt/` | dbt project: models, tests, analyses |
| `powerbi/` | Power BI project (PBIP) and its two check scripts |
| `reports/` | Findings, figures, result tables, dashboard screenshots |
| `docs/` | Project brief, decision log, A/B test plan |
| `.github/workflows/` | The automated checks |

## Data and licence

The code is under the MIT licence, see [LICENSE](LICENSE).

The data is the Open University Learning Analytics Dataset, licensed CC BY 4.0. It is downloaded by `src/download_data.py` and is not stored in this repository.

Kuzilek, J., Hlosta, M., Zdrahal, Z. (2017). Open University Learning Analytics dataset. Scientific Data 4, 170171. doi:10.1038/sdata.2017.171
