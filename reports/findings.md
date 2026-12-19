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

# The weekly contact list

Findings 6 to 8 turn the analysis into something a support team could use: a weekly list of students to contact.
They use every week from 2 to 25 of all 22 course runs. Choices: decisions D5 to D8 in the
[decision log](../docs/decision_log.md).

One limit applies to all three. The data records no contacts, so it shows who is at risk. It cannot show whether
contacting them helps.

## 6. After four silent weeks, most students never come back
![Return after silence](figures/06_return_after_silence.png)

| Days since the student was last seen | Seen again later | Never seen again |
|---|---|---|
| 0 to 6 | 98.5% | 1.5% |
| 7 to 13 | 91.7% | 8.3% |
| 14 to 20 | 82.6% | 17.4% |
| 21 to 27 | 71.5% | 28.5% |
| 28 or more | 24.7% | 75.3% |

This sets who the list is for. A list ranked on the whole roster fills with students who have already gone:
73 of every 100 names on a 10% list, in the 2014 course runs. So the list takes only students seen in the last 14 days.
Query: [return_after_silence.sql](../dbt/analyses/return_after_silence.sql).

## 7. A simple rule finds four in ten future dropouts while they are still active
![List sizes](figures/07_list_sizes.png)

The rule: among students seen in the last 14 days, take those who missed their latest assignment first, then
those with the fewest active days in the last 14. Each week the list holds 5% of the course run's roster, about
59 students on an average course run of 1,160.

Of the 12,286 students ever listed:

| When first listed | Students | Share |
|---|---|---|
| Will drop out, and still active | 4,227 | 34% |
| Will drop out, and already gone | 1,790 | 15% |
| Will stay | 6,269 | 51% |

- **Reach:** 10,274 students on the week 2 roster went on to drop out. The list reaches 4,227 of them (41%)
  while they are still active.
- **Warning time:** half of those 4,227 leave 8 or more weeks after they are first listed.
- **Workload:** a student stays on the list for 2.5 weeks on average, and half are first listed by week 8.

The simple rule was compared with two regressions, fitted on the 2013 course runs and tested on the 2014 ones.
Share of listed students who drop out later and are still active:

| Option | 5% list | 10% list |
|---|---|---|
| Simple rule | 35% | 31% |
| Regression on behaviour | 36% | 32% |
| Regression on behaviour and personal details | 38% | 33% |

The regressions gain 1 to 3 points. The one that uses personal details also changes who is listed: students with
low qualifications are 44% of the dropouts, 39% of the rule's list and 66% of that regression's list (10% list).
The rule was chosen because it is nearly as accurate, easy to explain to staff, and uses only what a student does.

A bigger list finds more students but is less of a target list. A 10% list reaches 58% of future dropouts in
time, yet over the whole course it contacts 64% of all students. Script:
[list_size_options.py](../src/list_size_options.py).

## 8. A test with about 3,100 students would show whether contacting helps
Without any contact, 49% of listed students drop out. A random half would be contacted and the other half would
not. To detect a cut from 49% to 44%, the test needs 1,561 students in each group.

| Smallest cut the test can detect | Students needed |
|---|---|
| 10 points | 772 |
| **5 points** | **3,122** |
| 3 points | 8,698 |
| 2 points | 19,588 |

One October intake is enough: the October 2014 courses listed 4,237 students. Plan:
[ab_test_plan.md](../docs/ab_test_plan.md). Script: [ab_test_plan.py](../src/ab_test_plan.py).
