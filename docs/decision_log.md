# Decision log

Every definition that changes a number, with the options, the choice and the reason.
Figures come from `src/decision_options.py`.

## Choices the data made for us

These five choices were not judgement calls. Once I had looked at the data, only one option made sense. The sections
after this one hold the choices that were judgement calls.

| # | Choice | Reason |
|---|---|---|
| S1 | Count enrolments, not people. One row = one student on one course run | 3,538 students enrolled more than once, and each attempt can end differently. Student 128510 withdrew from CCC-2014B and passed CCC-2014J, so they are two rows. This is why there are 32,593 enrolments but 28,785 students |
| S2 | When a student has several click rows for the same page and day, add them up | The click file has 10,655,280 rows but only 8,459,320 different combinations of student, page and day, so 2,195,960 rows are repeats. Copies of the same row would show the same click count. Tested in Phase 2: in 68% of repeated pairs the counts differ, and most repeats are forum pages, which students open several times a day. So these are separate visits, and I add them up. The choice changes no result: every definition below counts active days, not clicks |
| S3 | A score carried over from an earlier attempt ("banked") does not count as activity | 1,909 scores were carried over. The student did no new work for them, so they must not make the student look active |
| S4 | An assignment counts as missed only 7 days after its deadline | Late work is common. In FFF-2014J, 113 students handed in the first assignment up to 7 days late. Without the 7 days, all of them would be flagged. Changed with `deadline_grace_days` in `dbt/dbt_project.yml` |
| S5 | A warning sign is tested only on students who were still enrolled on the day it is checked | Students who had already withdrawn are all dropouts, and nobody can call them any more. Counting them makes the sign look stronger than it is: 58% against 31% for low early activity, instead of 54% against 29% |

## Decided (Phase 1)

### D1. Who enters the funnel?
**Choice: students still enrolled after day 0 (29,496; pass rate 52.2%).**
Not chosen: everyone who registered (32,593; 47.2%).
Reason: support during the course cannot reach someone who left before it began. The 3,097 early leavers are reported separately.

### D2. Who counts as dropped out?
**Choice: formal withdrawals, plus failed students with no activity in the final 56+ days (39.5%).**
Not chosen: formal withdrawals only (24.0%).
Reason: the official figure misses about 4 in 10 dropouts. 65% of failed students went silent for 56+ days, against 1.1% of students who passed.
Limit: silent quitting is inferred, not recorded by the university.

### D3. What makes a student "active" at the start?
**Choice: 3+ active days in the first 14 days (67.8% qualify).**
Not chosen: 1+ day in week 1, or 4+ days in the first 4 weeks.
Reason: one login is weak evidence, and by the end of week 4 many students have already left.

## Decided (Phase 2)

### D4. Is "active" a funnel step or a warning sign?
**Choice: a warning sign. It is not a funnel step.**
Not chosen: keeping it as step 2.
Reason: 3,222 of the 15,385 students who passed (21%) were not "active" by D3, so a strict funnel would have removed them and ended at 12,155 passes.
Effect: the funnel now ends at 15,356. The other 29 passes had no newly submitted assignment in the data.

## Decided (Phase 4)
Figures come from `src/compare_list_options.py`: built on the 2013 course runs, tested on the 2014 runs,
weeks 2 to 25, with a list of the top 10% of each course run each week picked by a simple rule.

### D5. Who is the weekly contact list for?
**Choice: students seen in the last 14 days who show warning signs.**
Not chosen: every student on the roster, ranked by dropout risk.
Reason: a contact can only help a student who is still there. Of every 100 students on the list, the chosen option
holds 31 who drop out but are still active, 11 who are already gone and 57 who stay. Ranking the whole roster holds
16, 73 and 11: it is rarely wrong but mostly too late.
Why it happens: after 28 or more silent days, 75% of students are never seen again
(`dbt/analyses/return_after_silence.sql`).
Cost: more than half the contacts go to students who would have stayed anyway.
Limit: no contacts are recorded in the data, so we cannot tell whether contacting a silent student would bring
them back.

### D6. How does the list pick its students?
**Choice: a simple rule. Students who missed the latest assignment come first, then the least active in the
last 14 days.**
Not chosen: a logistic regression on behaviour, or the same regression with personal details (education, area
deprivation, age, gender, disability, previous attempts, credits).
Reason: the regressions add almost nothing at the top of the list. Of every 100 listed students, 31 drop out
while still active under the rule, 32 under the behaviour regression and 33 with personal details. The rule can
be explained in one sentence and checked by a support manager.
Fairness: personal details change who is listed. Students with low or no qualifications are 44% of the students
who drop out, 39% of the rule's list and 66% of the personal-details list. For the most deprived fifth of areas
the figures are 22%, 22% and 38%.
Limit: across all recently seen students the regressions do rank better (AUC 0.75 and 0.76 against 0.65 for the
rule). The gain does not show in a list of the top 5% or 10%.

### D7. How many students are on the list each week?
**Choice: 5% of each course run's roster, about 59 students a week on an average course run of 1,160.**
Not chosen: 2% (about 24 a week) or 10% (about 117 a week).
Reason: 5% reaches 41% of future dropouts while they are still active, and contacts 44% of all students at some
point in the course. 2% is more accurate per contact but reaches only 23%. 10% reaches 58% but ends up
contacting 64% of all students, and 56 of every 100 names would have stayed anyway.
Figures come from `src/list_size_options.py`, over all 22 course runs, weeks 2 to 25.
Limit: the right size depends on how many contacts the team can make, which the data does not show. The size is
one setting, `list_share` in `dbt/dbt_project.yml`.

### D8. What is the smallest improvement the A/B test must be able to detect?
**Choice: 5 percentage points, a cut in dropout among listed students from 49% to 44%. This needs 3,122 students.**
Not chosen: 10 points (772 students), 3 points (8,698) or 2 points (19,588).
Reason: one October intake supplies enough students (4,237 were listed in October 2014). A test sized for 10
points would probably miss a real effect of 4 or 5 points, and a useful programme could be dropped. Proving a
2-point effect would take nearly three years.
Settings: two equal groups, 5% significance, 80% power. Figures come from `src/ab_test_plan.py`; the plan is in
`docs/ab_test_plan.md`.

## Decided (Phase 5)

### D9. Who is the dashboard for, and which pages does it have?
**Choice: four pages for the head of student support. 1. Overview. 2. Who is at risk. 3. The weekly contact list. 4. Does the list work.**
Not chosen: a management view only (funnel, retention, groups), or a working tool only (the weekly list).
Reason: the pages tell the whole story, from the problem to the action. The management pages alone would
repeat the charts in the findings report. The list alone would not show why it is needed.
Changed on review: the first plan had three pages. Page 3 mixed two jobs: the list staff would act on that week, and a chart of
what later happened to the listed students, which nobody knew that week. The look back now has its own page 4.
Also on review: the chart of dropout by deprivation of home area was taken off page 2 to keep the page readable.
The finding stays in `reports/findings.md`.
