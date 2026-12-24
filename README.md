# Student Retention and a Weekly Contact List

**Which online students are about to drop out, and who should the support team call this week?** I used 32,593 course
enrolments and 10.7 million records of student activity on the course website, from the Open University, to find out when students leave and which warning
signs come first.

**The answer: 4 in 10 students who start do not finish, and a missed first assignment is the clearest warning.** 84% of
the students who missed it dropped out, against 29% of the others. A weekly list of the 5% of students with the strongest
warning signs names 41% of future dropouts while they can still be reached. I recommend contacting students in the week
after a missed first assignment, and first trying the calls on one group of students to measure whether they work,
before making them routine.

📄 [Full findings](reports/findings.md) · 🧭 [Decision log](docs/decision_log.md) · 🧪 [A/B test plan](docs/ab_test_plan.md)

![checks](https://github.com/t3ema1/student-retention/actions/workflows/checks.yml/badge.svg)

![Dashboard overview: 39.5% of the students who started dropped out](reports/dashboard/1_overview.png)

*The data is real and anonymised: Open University, 22 course runs in 2013 and 2014. No calls were actually made.
Built with PostgreSQL, dbt, Python and Power BI.*

## What I found

1. **Four in ten students drop out.** The data holds 32,593 enrolments. 3,097 of them left before the course began, so the analysis and the dashboard count the 29,496 who started. Of those, 11,642 (39.5%) did not finish.
2. **Many leave without saying so.** 4,575 of them never withdrew formally. They just stopped taking part, so the official withdrawal figures miss them.
3. **They leave all through the course, not only at the start.** Two in three dropouts (7,751) had already handed in at least one assignment, and students keep leaving until about week 25.
4. **A missed first assignment is the clearest early warning.** Of the 3,274 students who missed it, 84% dropped out, against 29% of the others. But it catches only 28% of the students who later drop out, so it is not enough on its own.
5. **A call has to come early.** A student who has been inactive for less than two weeks nearly always comes back (more than 9 in 10 do). After four weeks of inactivity, 75% never return.
6. **So I built a weekly call list.** Each week it names the 5% of students with the strongest warning signs. It only picks from students who were active in the last 14 days, because of finding 5. The rule is simple: students who missed their latest assignment come first, then the least active.
7. **The list finds four in ten future dropouts in time.** 10,274 students were enrolled in week 2 and later dropped out. 4,227 of them (41%) appeared on the list while they were still active.

Full write-up with charts: [reports/findings.md](reports/findings.md).

## What I recommend

| | Why |
|---|---|
| **Contact students in the week after a missed first assignment** | 84% of them drop out, against 29% of the others. It is the strongest early sign |
| **Do not wait for silence** | After four inactive weeks, 75% of students never return |
| **Give the support team the weekly list, sized to the calls it can make** | At 5% it is about 59 names a week per course run, and it names 41% of future dropouts while they are still active |
| **Test the calls before rolling them out** | The data has no record of calls, so their effect is unknown. One October intake (3,122 students) is enough to detect a fall in dropout from 49% to 44% |

## The dashboard

The Power BI project is in [powerbi/](powerbi/). Open `powerbi/StudentRetention.pbip` with Power BI Desktop. It reads the `reporting` schema in PostgreSQL.

Page 1, the overview, is at the top of this page.

**2. Who is at risk.** Which groups and early signs go with dropout?
![Who is at risk](reports/dashboard/2_who_is_at_risk.png)

**3. Weekly contact list.** Which students should staff call this week?
![Weekly contact list](reports/dashboard/3_weekly_contact_list.png)

**4. Does the list work.** Looking back, how many listed students did we reach in time?
![Does the list work](reports/dashboard/4_does_the_list_work.png)

## How it is built

The data passes through six steps. Each step makes it a little more useful.

```mermaid
flowchart LR
    A[1. Store] --> B[2. Clean] --> C[3. Combine] --> D[4. Answer] --> E[5. Arrange] --> F[6. Show]
```

| Step | What happens | Technical name |
|---|---|---|
| 1. Store | The seven published files are loaded into a database, unchanged | raw, in PostgreSQL |
| 2. Clean | Each file is tidied: text becomes numbers, column names become clear | staging |
| 3. Combine | The files are joined into one row per student, and one row per day a student was active | intermediate |
| 4. Answer | Tables that answer the questions: how far students get, who is still there each week, who goes on the weekly list | marts |
| 5. Arrange | The same answers, arranged so the dashboard can filter them by course and week | reporting, a star schema |
| 6. Show | The four-page dashboard | Power BI, 8 tables and 42 measures |

Python loads the files in step 1. Steps 2 to 5 are written in SQL and run in order by dbt (23 models). In bronze, silver
and gold terms: step 1 is bronze, steps 2 and 3 are silver, steps 4 and 5 are gold.

### How I know the numbers are right

- **92 automatic tests** run after every build. For example: the number of students can never grow from one funnel step
  to the next, and each week's list may only use what was known in that week.
- **Two scripts check the dashboard**: `powerbi/check_model.py` compares the Power BI model with the database, and
  `powerbi/check_report.py` checks that every chart points at a field that exists.
- **GitHub rebuilds everything from zero on every change.** The green badge at the top means it passed.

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
python src/run_dbt.py build        # builds the 23 models and runs the 92 tests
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

## How I used AI

I built this with Claude Code, an AI assistant that wrote the code. I chose the direction, questioned the results and decided
what to keep. For example, I asked whether the biggest drop in the funnel was only large because that step lasts longer. It
was, so the findings now also show the risk per week, which is three times higher before the first assignment.
The [decision log](docs/decision_log.md) shows each choice I made, what I rejected, and why.

## Data and licence

The code is under the MIT licence, see [LICENSE](LICENSE).

The data is the Open University Learning Analytics Dataset, licensed CC BY 4.0. It is downloaded by `src/download_data.py` and is not stored in this repository.

Kuzilek, J., Hlosta, M., Zdrahal, Z. (2017). Open University Learning Analytics dataset. Scientific Data 4, 170171. doi:10.1038/sdata.2017.171
