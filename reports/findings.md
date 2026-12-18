# Funnel and retention findings

Based on 29,496 students still enrolled after day 0 (one row per course enrolment). "Dropped out" means the student withdrew, or failed after
at least 56 silent days at the end of the course. Definitions: [decision log](../docs/decision_log.md).

## 1. Two in three dropouts leave after handing in an assignment
![Funnel](figures/01_funnel.png)

39.5% of students dropped out (11,642). Of those, 7,751 (67%) had already submitted at least one assignment.
Support that stops after the first weeks would miss most of them.

The later step is larger because it lasts longer, not because students leave faster. Per week, the risk is about
three times higher before the first assignment is submitted:

| Period | Dropouts | Student-weeks | Dropouts per 100 student-weeks |
|---|---|---|---|
| Before the first submitted assignment | 3,891 | 111,098 | 3.5 |
| After it | 7,751 | 684,228 | 1.1 |

A student-week is one student enrolled for one week. Half of the students who submit do so by day 20.
266 of the 7,751 have a first submission dated after their exit day; moving them to the first row does not change
the picture. Query: [loss_per_week_by_period.sql](../dbt/analyses/loss_per_week_by_period.sql).

## 2. Students keep leaving until about week 25
![Weekly loss](figures/02_weekly_loss.png)

After the first weeks, courses lose roughly 1% to 2% of their remaining students every week.
Half of all dropouts happen after day 73.

How silent quits are dated: these students have no withdrawal date, so the chart uses the day they were last seen
(their last click or submission). The 56 silent days are counted back from the end of the course, so the label is
only known once the course is over. 1,835 of the 4,575 silent quitters were last seen in the first 8 weeks.

The week 0 bar is mostly students who never showed up. 456 of its 582 silent quits have no click or submission from
day 0 onwards, and are dated to day 0. Query: [silent_quit_dating.sql](../dbt/analyses/silent_quit_dating.sql).

Two things to keep in mind when reading the last weeks:
- The chart adds together courses that run for 33 to 38 weeks, and a silent quit cannot be dated inside the last
  8 weeks of its own course. The last possible week is 25 for the shortest course and 30 for the longest, so the
  orange bars shrink from week 26 partly by design. Withdrawals alone also fall, from about 0.9% a week in weeks
  21 to 24 to about 0.5% in weeks 26 to 32, so part of the decline is real.
- From week 34 only the longer courses are still running: 21 of the 22 course runs in week 34, 13 in weeks 35 to 37
  and 9 in week 38. Only 20 students withdrew in those weeks, 19 of them in week 34.

The week 1 peak should not be read as behaviour. 723 students were withdrawn on the same day (day 12) across all
seven October 2014 courses, and 39% of them had never been active. It looks administrative, but the data does not
say why.

## 3. The course matters
![Retention by course](figures/03_retention_by_course.png)

Dropout runs from 20% (course AAA) to 48.5% (course CCC). The courses are anonymised, so we cannot tell why.

## 4. Some groups face higher risk
![Groups](figures/04_groups.png)

After allowing for course, region and the other factors, dropout is higher for students with no formal
qualifications (+20 points), below A Level (+13) and from the most deprived areas (+13). These are links, not causes.

| Check | Below A Level | No formal quals | Most deprived fifth | Disability | Repeating |
|---|---|---|---|---|---|
| Main result | +12.9 | +20.3 | +12.8 | +6.1 | +9.9 |
| Without the 723 one-day withdrawals | +12.5 | +18.2 | +12.0 | +6.5 | +10.3 |
| Formal withdrawals only | +7.4 | +15.5 | +6.2 | +7.0 | **+0.3** |

The result for repeating students depends on the definition: they quit silently more often, but do not formally
withdraw more often.

## 5. A missed first assignment is the strongest early sign
![Early signs](figures/05_early_signs.png)

| Sign | Students flagged | Dropout if flagged | Dropout if not |
|---|---|---|---|
| First assignment not in 7 days after the deadline | 3,274 | 84% | 29% |
| Active on fewer than 3 of the first 14 days | 8,557 | 54% | 29% |

Each comparison uses only students who had not withdrawn on the check day.

Two limits for anyone acting on this:
- The missed assignment finds only 28% of the students who go on to drop out (2,740 of 9,726).
- It is often late: 39% of those 2,740 showed no activity after the check day.
